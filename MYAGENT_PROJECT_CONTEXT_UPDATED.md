## 2026-12-13 — Trusted Local Host test correction (VALIDATION PENDING)

The developer's rerun found that the previous purported fixture/lint correction had not actually modified the test file: both fixtures still passed the unresolved macOS Python executable path, and the test import ordering and nested context managers were unchanged. Commit f5a6befe5edf94ce02a99c8cab18695e3249160b explicitly fixes both fixtures with Path(sys.executable).resolve(), sorts imports and combines the context managers. The prior developer result remains 192 ComfyUI tests with 2 errors, 15 supervisor tests passing, and two Ruff findings. The follow-up must be rerun before acceptance. No successful local process launch or model-backed video generation is established.

## 2026-12-13 — Current Batch F / ADR-144 checkpoint

The universal ComfyUI video Driver and its opt-in Backend production-composition seam are source-implemented. Developer-reported local validation for the composition increment is accepted: 187 ComfyUI tests passed, including 5 composition, 8 Driver and 15 process-supervisor focused tests; targeted Ruff passed; targeted compileall and repository-root diff-check reported no errors. Validation record: `docs/history/VALIDATION_LOG.md`. Accepted source checkpoint: `617f38111557a00a5ea9fcd89d47e7e030a1bad5`.

**Current limitation:** the native ComfyUI XPC service still returns fail-closed capabilities and refuses process lifecycle operations. Production model/template/node-package catalogs are not populated, so the Driver is not registered by default and model-backed ComfyUI image/video generation is not available.

**Next bounded work:** implement and validate the native Trusted Local ComfyUI process lifecycle without claiming OS sandboxing; keep all capabilities disabled until the signed macOS lifecycle and process-identity gates are independently accepted.

## 2026-12-13 — ADR-144 ComfyUI video Driver production composition seam (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the release-owned Backend composition bridge for the universal ComfyUI video Driver. It binds workflow execution to the exact process supervisor, validates Runtime launch identity and loopback endpoint provenance, requires the release node-admission catalog, and closes the supervisor on shutdown. The registration hook is opt-in and does not run by default because the native XPC Host and production model/template/package catalogs are not yet qualified. Source commit: `2acb927045c63b5af4505c487e990ff2defd9e19`. Local validation is pending.

## 2026-12-13 — Batch F ComfyUI managed data-root identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend ComfyUI launch contract now requires an existing managed data root with `models/`, `input/`, and `output/` directories; its path participates in the exact filesystem-scope fingerprint. This aligns process launch identity with the artifact resolver's namespaces but does not yet configure or launch ComfyUI. Native Host implementation, API/Driver composition, production templates and model-backed image/video inference remain pending. Local validation is pending.

## 2026-12-13 — Batch F managed-model validation error correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Restored the established COMFYUI_MODEL_CATEGORY_UNSUPPORTED error for absent/unsupported model categories while preserving COMFYUI_MODEL_CAPABILITY_INVALID for malformed or incomplete paired architecture/format metadata. Added regressions for invalid identifiers and incomplete pairs. Source-only correction; local validation pending.

## 2026-12-13 — Batch F model-inventory-backed workflow dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed model records now support paired architecture and artifact-format metadata, and the common ComfyUI workflow execution service can resolve an exact reviewed template using that managed record plus task and mode. The primary model reference must be bound in the application-owned template graph. Dispatch reuses the established package, live-node-schema, managed-artifact hash, compiler, bounded execution and output validation gates. This is source-only; production catalog population, Runtime host, API/Driver integration and model-backed image/video inference remain pending. Local validation is pending.

## 2026-12-13 — Batch F explicit Trusted Local supervisor mode (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ComfyUI supervisor now has an explicit opt-in Trusted Local execution posture distinct from strict sandboxed execution. The default remains sandboxed. Trusted Local is accepted only with an explicit host capability and reports no OS network-egress denial or filesystem confinement; no sandbox claim is made. This increment changes the contract and fake-host tests only. A real Trusted Local process host, bootstrap wiring, production model-family templates, image/video Drivers and model-backed inference remain pending. Local validation is pending.

## 2026-12-13 — Batch F universal ComfyUI template capability resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The immutable ComfyUI workflow template contract now carries exact model-architecture, artifact-format and execution-mode selectors. The template catalog resolves exactly one template using task + architecture + artifact format + mode; unsupported combinations and ambiguous matches fail closed. The selector declaration is included in the template fingerprint. Architecture identifiers are trusted model-inventory identifiers, not a compiled family-name allowlist. This is a source contract increment only: production catalogs, Trusted Local Runtime/process lifecycle, image/video API/Driver composition and model-backed inference remain pending. Local focused tests, Ruff, compileall and root diff-check are pending.

## 2026-12-13 — XPC peer PID cross-check added; local rerun pending

The test-only XPC client now captures the peer PID from the same `NSXPCConnection` that returned probe evidence and requires it to match the service-reported PID before Security.framework code-signature validation. This uses public Foundation PID metadata, not an audit token and not a PID-reuse-proof process-incarnation binding. The prior developer-local run passed the preceding PID-based probe, but predates this increment. Rerun the dedicated Release XPC orchestration before accepting the new check. Network denial, filesystem confinement, child inheritance and sandbox-attributed denials remain unqualified; all production ComfyUI capabilities remain fail-closed.

## 2026-12-13 — Batch F Release XPC orchestration PASS; PID identity follow-up pending

Developer-reported `run_comfyui_isolation_tests.sh` output completed with **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. Both XPC bundles passed strict signature verification and designated-requirement checks. Signed `Info.plist` metadata and clean probe-enabled Release/production entitlement and identity metadata comparisons reported PASS. This accepts the live XPC identity/AF_UNIX smoke-test and signature-comparison slice only; it does not prove network denial, filesystem confinement, child inheritance or sandbox-attributed denials.

A follow-up source increment now independently resolves the service-reported PID to a live, dynamically validated code object and compares its signing identity with the XPC response. This is PID-based Security.framework verification, not an XPC-message audit-token binding. Local validation of this follow-up is pending. All ComfyUI host capabilities remain fail-closed; Custom Node execution remains disabled; `VIDEO_DRIVER_NOT_REGISTERED` remains.

## 2026-12-13 — XCTest signing-entitlement distinction in ComfyUI XPC validation (SOURCE CORRECTION COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported `codesign` inspection found XCTest-injected `temporary-exception.files.absolute-path.read-only = [/]` and testmanagerd Mach lookup entitlements on the nested XPC service after `xcodebuild test`. The Xcode target's resolved settings still select the declared service entitlement file and disable base-entitlement injection; the extra values are introduced by the XCTest signing action and do not appear in the Production Archive.

The isolation orchestration now rebuilds the probe-enabled Release Runner outside the XCTest action before comparing signed service entitlements. This makes the test-side signature comparison meaningful. The live XCTest probe only checks service identity and an AF_UNIX socketpair; its XCTest-signed execution environment is not evidence of filesystem confinement. Local rerun is pending; all ComfyUI host capabilities remain fail-closed and `VIDEO_DRIVER_NOT_REGISTERED` remains.

## 2026-12-13 — Release Xcode build and bounded ComfyUI XCTest validation PASS

The developer-reported Release `ComfyUIIsolationTests` run completed with **TEST SUCCEEDED**. Candidate staging and the `Package Python Backend` build phase completed; all seven evidence-evaluator tests and the reported RunnerTests passed. The command enabled `ENABLE_TESTABILITY=YES` but did not define `COMFYUI_ISOLATION_PROBE`, so the live XPC probe test was not compiled or run. The dedicated XPC orchestration/production Archive comparison and OS-level adversarial isolation probes remain pending. No ComfyUI host capability, Custom Node execution or video Driver is enabled; `VIDEO_DRIVER_NOT_REGISTERED` remains.

## 2026-12-13 — Managed CPython packaging cache lifecycle correction (SOURCE COMMITTED; XCODE PACKAGE PHASE PASS)

The macOS backend packaging script now preserves the pinned CPython archive cache under Xcode `DERIVED_FILE_DIR`, outside the package staging directory deleted on every invocation. Reuse remains gated by the exact pinned asset size and SHA-256. Cache-root symlinks and non-regular cache entries fail closed; cache misses use unique temporary files, verify the downloaded size/digest and atomically publish the archive. Extraction remains per-build and the runtime is still copied and signed into the Offline Runtime XPC Service bundle.

Developer-reported Release xcodebuild test execution completed successfully, including the `Package Python Backend` phase. This establishes that the packaging phase completed in that build; the run did not separately verify cache reuse/persistence, signed XPC runtime behavior, Worker readiness or execution capability. See `docs/history/VALIDATION_LOG.md`. Normative desktop boundary: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`; validation record: `docs/history/VALIDATION_LOG.md`.

## 2026-12-12 — Batch F ComfyUI common video-output inspection integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model-family-neutral `ComfyUIWorkflowExecutionService` now runs every returned video artifact through the existing `inspect_video_output()` contract before returning a successful workflow result. Inspection runs off the asyncio event loop, sequentially to bound CPU/memory pressure, and the total video-artifact batch is capped at 512 MiB. The immutable result carries typed container, codec, dimensions, frame count, FPS, duration and inspection-depth evidence. Unsupported/malformed formats (including WebM, which the common inspector does not support) fail closed; this does not register a Driver or change `VIDEO_DRIVER_NOT_REGISTERED`.

Source commit: `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`. Added focused regressions for valid MP4 inspection and rejection of unsupported WebM. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. This increment does not establish a ComfyUI Runtime, process host, production workflow/template catalog, model-backed video generation or visual-quality acceptance.
## 2026-12-12 — Batch F ComfyUI dedicated XPC service scaffold (ADR-144)

Added a separate `ComfyUIHostService.xpc` target, Runner client and bounded fail-closed protocol. Both XPC peer directions pin bundle identity and expected Team ID. The service has App Sandbox only, grants no network or shared-container entitlement, reports every isolation capability false and refuses launch/cancel/stop. This does not launch ComfyUI, execute Custom Nodes or register image/video Drivers. macOS build/XCTest, signed Release and adversarial isolation validation are pending. Normative contract: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.8.

## 2026-12-12 — Batch F ComfyUI native-host boundary audit

The current Offline Runtime XPC subsystem was inspected and excluded from reuse as a ComfyUI host. Its Worker allowlist is limited to fixed package-environment commands, production command execution is disabled, and its entitlement/storage design does not establish a secure ComfyUI local API channel or exact Runtime/node/model filesystem scope. The next Batch F source step is a separate ComfyUI-specific XPC host with signed Release and adversarial macOS qualification for helper identity, child sandbox inheritance, network-egress denial, exact filesystem scope, process-incarnation attestation, cancellation and orphan reaping. This audit does not enable host readiness, Custom Node execution or image/video Drivers. Normative details: docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md §11.7.

## 2026-12-12 — Batch F ComfyUI process-supervisor boundary (SOURCE COMMITTED; NATIVE HOST PENDING)

Added `backend/agent/inference/comfyui_process_supervisor.py` as the Backend lifecycle gate for an app-owned ComfyUI process. It accepts only an exact Runtime/package-set/filesystem-scope launch identity, requires a verified native isolation host, requires sandbox + network-egress denial + exact filesystem-scope enforcement, binds the returned process incarnation to a loopback endpoint, and revalidates process ownership synchronously before every execution API call. Custom Node mode additionally requires an explicit host capability. The Backend has no subprocess fallback.

This is the Backend supervisor/orchestration contract only. The production macOS XPC host, signed helper capability implementation, Runtime source/manifest qualification, production node/template catalogs and image/video Driver registration remain unimplemented. Therefore no ComfyUI execution capability is enabled by this increment. Developer-local tests/Ruff/compileall/diff-check are pending.

## 2026-12-12 — Batch F ComfyUI node package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the existing UMRP one-use consent binding for an exact ComfyUI Runtime plus node-package closure and a package installer that acquires immutable GitHub source files by pinned revision, checks each declared size/SHA-256, atomically publishes inert package directories under a cross-process lock, and re-verifies the complete closure. No Custom Node Python is imported or executed; process isolation and Driver/API integration remain pending. Local validation is pending.

## 2026-12-12 — Batch F ComfyUI model-family-neutral execution composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_workflow_execution.py` to compose the immutable workflow catalog, measured node-package closure, live node inventory, managed-artifact resolver, typed compiler and bounded execution API. Each invocation selects an exact application-owned template ID/version; caller workflow JSON is not accepted. The service re-verifies package closure, live socket schemas and managed artifact digests before compilation, then checks output node identity and image/video task kind after execution. This is the shared model-family-neutral execution pipeline for image and video templates.

Production family templates/package records, ComfyUI process supervision and OS isolation, UMRP-bound package acquisition/installation, Driver/Provider/API/Chat registration and model-backed qualification remain pending. Developer-local validation is pending; no PASS is claimed.

## 2026-12-12 — Batch F ComfyUI execution transport hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compiled-workflow execution transport now requires an injected process-shared execution lease in addition to the process-ownership verifier. The lease serializes all MYAGENT clients that share one ComfyUI process, preventing the global ComfyUI interrupt endpoint from racing another MYAGENT workflow. Execution uses an end-to-end asyncio deadline, interrupts submitted work on cancellation/failure, rejects completed error histories immediately, and validates the exact declared output-node set. Focused regression coverage was updated. This remains a transport component, not a registered image/video Driver; local validation is pending.

## 2026-12-12 — Batch F ComfyUI bounded execution API transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ADR-144 Batch F now includes a bounded ComfyUI execution transport in `backend/agent/inference/comfyui_execution_api.py`. It accepts only compiler-produced workflow values, checks a caller-supplied MYAGENT process-ownership predicate before every request, restricts transport to numeric loopback, and limits requests to prompt submission, exact prompt history, interruption and output retrieval. It serializes executions per client, bounds graph/response/output sizes, binds retrieved outputs to declared output nodes, rejects path traversal and validates media signatures plus SHA-256. Focused tests are in `backend/tests/test_comfyui_execution_api.py`.

This is a source increment only. Process supervision, isolated Custom Node installation/execution, production workflow/package catalogs, image/video Driver and API/Chat composition, exact model-family/host qualification and model-backed acceptance remain unimplemented. Local validation is pending; no PASS is claimed.

## 2026-12-12 — ADR-146 ComfyUI pre-install UMRP node-set plan binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ComfyUI admission catalog now resolves an immutable recursive `ComfyUINodePackageSetPlan` before package acquisition/installation. A separate `ComfyUIRuntimeNodeSetPlanBinding` binds that exact approved package plan to a trust-verified, version-pinned ComfyUI Runtime candidate; the plan can later verify that measured installed package identities exactly match the reviewed closure. This separates pre-install review identity from the prior post-install measured-inventory binding. The compiler-admission projection now uses the same recursive closure plan and exact transitive installed-package inventory. Ten focused regression tests were added. Local validation is pending.

No UMRP consent/API or durable operation integration, package acquisition/installation/publication, activation, process launch or Custom Node execution is enabled. The next increment must connect this plan to existing UMRP authorities and define immutable package publication/rollback ownership. The dedicated macOS Helper/XPC isolation gate remains open; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. See `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.3 and UVG-01 increment 9.

---

## 2026-12-12 — ADR-146 ComfyUI Runtime/node-set identity binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The new `ComfyUIRuntimeNodeSetBinding` pure-domain resolver binds one trust-verified signed ComfyUI Runtime candidate to an exact approved node-package dependency closure and verifier-measured installed identities. It pins the Runtime candidate/Manifest fingerprint separately from the node admission catalog and exact package-set fingerprint. It rejects incomplete Runtime review/probe evidence, missing/unapproved node packages, dependency cycles/drift and extra or mismatched measured identities. Eleven focused regressions were added. Local validation is pending.

This is only the deterministic identity primitive, not the complete UMRP consent/operation bridge. No consent persistence/API, acquisition, installation, package publication, activation, process launch or Custom Node execution was added. The dedicated macOS helper/XPC isolation design remains an execution blocker; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. See `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.2 and UVG-01 increment 8.

---

## 2026-12-12 — ADR-146 UMRP and ComfyUI host-isolation audit (EXECUTION BLOCKED)

The existing UMRP candidate-bound consent, durable install-operation manager, Runtime Manifest v2 installer, Runtime Registry and activation/rollback lifecycle were audited. The generic Runtime installer is not a general arbitrary Python package installer; the ComfyUI node-package verifier remains measurement-only. The existing Runtime Extension Host's Wasmtime sandbox applies to signed WebAssembly modules, not Python Custom Nodes.

Upstream ComfyUI's security policy treats anyone with access to its URL as trusted and Custom Nodes as arbitrary Python. Loopback binding and origin middleware do not provide MYAGENT process authentication; `--offline` is not server-side Python egress isolation; whitelisted packages may run `prestartup_script.py`. On macOS, child processes inherit the parent App Sandbox, and a distinct entitlement boundary requires a helper/XPC design. ADR-104 Darwin hard per-process memory isolation remains open.

The pure-domain Runtime/node-set identity binding primitive is now source-implemented, but it does not yet create a consent session or durable operation. No Custom Node acquisition/install/import/execute, process launch or Driver registration is authorized. The remaining lifecycle work is to integrate the composite binding with the existing server-owned one-time UMRP review/consent and operation manager (without fake Runtime records or parallel trust/consent stores); execution additionally remains blocked until a dedicated macOS helper/XPC isolation design passes security and adversarial acceptance. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. Details: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §§11.1–11.2 and UVG-01 increments 7–8.

---

## 2026-12-12 — ADR-146 ComfyUI verified installed node-package inventory (FOCUSED LOCAL VALIDATION PASS)

Developer-reported macOS validation: **80/80** focused ComfyUI tests passed; scoped Ruff reported **All checks passed!**; targeted compileall and repository-root `git diff --check 9d6c554db8f7527e21ea4991b305fce3e13277cf..HEAD` completed without diagnostics. The command transcript did not include local `git rev-parse HEAD`; GitHub `main` at documentation time was `0a862006f0a68f03d477e037b3251d91cd9cfbc2`, so the exact local checkout SHA was not independently echoed.

The filesystem-backed verifier checks exact approved node-package/dependency records, file inventory, sizes and SHA-256 digests beneath the configured MYAGENT-owned package root, rejecting symlinks, hard links, non-regular files, missing/extra files, dependency drift and concurrent replacement. Its measured identities integrate with the existing node-admission catalog resolver.

This is focused source validation only. It does not install/import/execute Custom Nodes, establish process isolation or consent, qualify a ComfyUI Runtime, attest a running ComfyUI process or register an image/video Driver. Production package/template records remain empty; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. Explicit-consent acquisition, isolated installation/activation and process-level sandboxing remain future work through existing UMRMP lifecycle authorities. Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-12 — ADR-146 ComfyUI node/workflow catalog foundations (FOCUSED LOCAL VALIDATION PASS)

Developer-reported macOS validation on main HEAD fe6e7bc4385d4e6860dde44ccb2757fa751af8fd: all **68/68** focused ComfyUI tests passed; scoped Ruff reported All checks passed!; targeted compileall and repository-root git diff --check 04bcdff07abbf73cae93d8b8fe7017084445eeee..HEAD completed without diagnostics. The two catalog-test identifier corrections are committed as 0df385310f13afbd904e9c8fb0f4dac60424a3e6 and fe6e7bc4385d4e6860dde44ccb2757fa751af8fd. Detailed evidence is recorded in docs/history/VALIDATION_LOG.md.

This accepts the focused ADR-146 ComfyUI discovery/compiler/artifact/catalog source-validation gate only. No production package/template entries are populated; no verified package inventory, installer, process isolation, Custom Node execution or Driver registration is enabled. ComfyUI video remains unavailable with VIDEO_DRIVER_NOT_REGISTERED.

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

The subsequent ADR-146 socket-schema hardening source increment is committed but not yet locally validated. It preserves bounded per-socket configuration/COMBO metadata, enforces numeric min/max/step and exact COMBO values, compares full admitted schemas and binds node-schema fingerprints into the canonical workflow fingerprint. No ComfyUI image/video Driver is registered; video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The preceding API/compiler/artifact-resolver source was developer-locally validated on `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46/46 focused tests, Ruff, compileall and root diff-check passed. The latest socket-schema increment is not included in that run.

---

## 2026-12-12 — ADR-146 ComfyUI resolver Ruff correction (FOCUSED VALIDATION PASS)

Developer rerun on `5ea7b9d04ffcc52a8f30491e95faceb4844058d8` reported 46/46 focused ComfyUI tests passing, targeted compileall clean and repository-root diff-check clean. Ruff identified TRY203 in the resolver's redundant catch-and-reraise block; removed it in `10dbb67039a2e51fd005042efd9e75f718fd53b0`. Developer-reported local validation on `ca98a79704f3fc46f6535d409bbd10b9514386ea` passed 46/46 focused tests, scoped Ruff, targeted compileall and root diff-check. The later socket-schema increment remains pending.

---

## 2026-12-12 — ADR-146 ComfyUI Batch F resolver correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed artifact resolver now distinguishes a missing/mismatched requested inventory record (`COMFYUI_MANAGED_REFERENCE_UNRESOLVED`) from an invalid reference set containing unrelated extra records (`COMFYUI_MANAGED_REFERENCE_SET_INVALID`). Symlink classification now performs no-follow metadata checks before descriptor-relative `O_NOFOLLOW` opens, preserving the stable symlink error code across platform errno differences without weakening descriptor-based file verification. Added a regression for extra inventory records and synchronized the ComfyUI contract. Source commits: `3100ab878b5fd07bc692b8b8f4183dd76afcbc5a`, `82e95efc0ecfbeca513e6056ad257164ca3f583f`, `2061454fcf8587e931dfdaa5f692522c7c7b5fb1`, `8c1c4b38cecc14fe8199261e9e3f567101773906`. Developer-reported focused local validation on `ca98a79704f3fc46f6535d409bbd10b9514386ea` passed 46/46 ComfyUI tests, scoped Ruff, targeted compileall and root diff-check. This evidence covers the resolver correction; it does not cover the later socket-schema increment.

---

## 2026-12-12 — ADR-144 Batch F / UVG-08 ComfyUI video blocked decision

Batch F delivered the explicit UVG-08 blocked-decision artifact: ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The existing ComfyUI adapter is strictly T2I: only `safetensors + text_to_image` is executable, generic `generate()` fails closed, and it neither calls the ComfyUI server/API nor accepts workflow JSON/custom nodes. No video Driver was registered and no production code was changed. The existing ComfyUI upstream source pin `v0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618` is not a video API/workflow qualification or an admitted Runtime. Exact video workflow/node allowlist, model manifest, signed Runtime closure/probes, local API boundary, output/provenance contract and adversarial acceptance are documented as re-entry prerequisites in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. This is a deliberate fail-closed outcome, not ComfyUI video support. No local tests or Runtime/model-backed validation were run for this documentation-only batch.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX API lifecycle regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a positive Backend API regression for the restricted CogVideoX Chat route: exact model/Runtime preflight fingerprint binding, application-owned Driver registry dispatch, transient MP4 asset ownership/retrieval, completed progress and bounded adapter invocation. The deterministic fixture does not constitute real inference or CUDA qualification. Local Backend/Ruff/compileall/diff validation is pending. Source test commit: `8986d1253a86b02e5aa7d9382be46367f805d009`. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-12 — ADR-144 Batch E Provider inventory fallback correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Provider-list Driver projection now falls back only for the model-inventory endpoint's expected HTTP 503 response. Other HTTP statuses and unexpected runtime/programming exceptions propagate. Added API regressions for the expected 503 fallback and both propagation paths. Implementation commit: 403afc531003bfbb1e5a1613c68edb30ceebfe8b; regression-test commit: 2acf680cf19f390eb644223bc0b0edc6b6f4cf78. Developer-local Backend validation is pending. Batch E remains PARTIAL; production model/package, signed CUDA Runtime, real inference, decoded-frame visual and provenance acceptance remain open. Details: docs/history/VALIDATION_LOG.md.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX Provider/readiness/Chat bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The restricted CogVideoX Chat bridge is source-implemented: Provider-store v2 persists Driver identity and reads legacy v1 records; Backend readiness re-resolves the exact package and signed Runtime and returns a generic preflight descriptor plus exact model/Runtime fingerprints; Flutter uses the shared descriptor-driven preflight and dispatches to the dedicated CogVideoX endpoint; Backend rejects package/Runtime fingerprint drift with `VIDEO_CAPABILITY_CHANGED`. The Wan route/profile remains unchanged. Source code and focused regressions are committed on `main` through `0615a77fe914db91c35a55df4c820d3d5d5ef533`; local Backend/Flutter validation is pending. Batch E remains PARTIAL, and exact production model/Runtime, real CUDA, decoded-frame visual and provenance acceptance remain open. See `docs/history/VALIDATION_LOG.md`, `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`, ADR-144 and the universal video runtime contract.

---


## 2026-12-12 — ADR-144 Batch E CogVideoX API integration focused validation PASS

Developer-reported local validation: the focused seven-module Backend selection passed **86/86 tests** (2.606s; `OK`) on API integration revision `c74547b5d345263af34e29c576f25bca64983a33`; targeted compileall and `git diff --check` completed without diagnostics. The scoped Ruff run initially found one import-order issue, fixed in commit `67ece9542098eef5ca0e138dc4bfe0804356646d`; scoped Ruff rerun then reported **All checks passed!** Validation is recorded in `docs/history/VALIDATION_LOG.md`.

Batch E now has a separate CogVideoX Backend generation endpoint and verified Provider package-registration path. At this earlier API-only revision, Chat frontend/UI invocation remained open; that status is superseded by the newer CogVideoX Chat bridge source entry above. Exact trusted model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference, decoded-frame visual review and provenance acceptance remain open; Batch E remains PARTIAL and no production CogVideoX support is advertised.

---


## 2026-12-12 — ADR-144 Batch E CogVideoX canonical identity correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

The latest developer-local resolver run reported 82 tests with one error at `VideoModelIdentity` construction: the inventory's composite `repo_id@revision` value contains `@`, which is not permitted by the shared model identity token contract. The resolver now uses repository ID for `model_id` and preserves the immutable revision in its separate field; exact composite inventory/source matching remains enforced. The positive resolver test now asserts this canonical identity split. Source commits: `3860df6a72007f07904db423d4e5409f2723fa23`, `8a3cf717419655530cc05f2302a8b51eaf624128`. Local rerun is pending. No digest/revision validation was weakened. API dispatch, signed CUDA Runtime qualification and real inference remain open.

---

## 2026-12-12 — ADR-144 Batch E CogVideoX resolver path-canonicalization correction (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-local validation of the initial package-resolver slice reported 81 tests with 2 failures/errors: both were raised as `COGVIDEOX_MODEL_PACKAGE_DIGEST_MISMATCH`; the positive package fixture and wrong-pipeline-class fixture were blocked by a completion-record absolute-path comparison. The completion marker records the downloader's original path spelling, while the resolver canonicalizes the package/file path (macOS temporary directories may expose a `/var` versus `/private/var` alias). The resolver now validates that the recorded path is absolute, non-symlinked, exists and resolves to the exact verified package file before separately checking size and SHA-256. Added a regression rejecting completion-record path drift. The prior run's Ruff, compileall and diff-check passed, but this correction is not yet locally validated. No digest check was relaxed. API dispatch, signed CUDA Runtime qualification and real inference remain open.

Source commits: `410e0610efb21e34a70dbd6e0440d8f797cb26b2`, `9cbe448ee1fc6694ca85b88b89a30dec6f9b94bd`. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`.

---

## 2026-12-11 — ADR-144 Batch E CogVideoX package resolver source slice (VALIDATION PENDING)

Added a strict package resolver and focused regressions for pinned CogVideoX T2V Diffusers packages, exact package identity, complete file-set and digest verification, and single Safetensors primary-artifact enforcement. The resolver is not yet wired into API dispatch; local validation is pending. Runtime qualification and real CUDA/visual acceptance remain open. See `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md` and `docs/history/VALIDATION_LOG.md`.

---



## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics validation PASS

Developer-reported local validation on `main` HEAD `8d15c00bd86de46279577b06e0cd7b934e4468b7`: focused Backend suite **74/74 passed**, scoped Ruff passed, targeted compileall and root diff-check completed without diagnostics. This accepts the focused Driver diagnostics and API/asset compatibility source slice only. CogVideoX API dispatch, package manifest resolution, progress/Chat integration, signed CUDA Runtime qualification, real inference and visual acceptance remain open. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`.

---



## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics interoperability (SOURCE COMMITTED; VALIDATION PENDING)

The CogVideoX Diffusers Driver now projects inspection, duration and effective generation parameters into the shared API diagnostics vocabulary, with a focused regression. This is preparatory interoperability only: the Wan-specific API route remains unchanged; CogVideoX request dispatch, progress/Chat integration, exact trusted model manifest and signed CUDA Runtime qualification, real inference and visual acceptance remain open. Local validation for this latest source slice is pending. See the ADR-144 roadmap and `docs/history/VALIDATION_LOG.md`.

---



## 2026-12-11 — ADR-144 Batch E / UVG-07 CogVideoX Driver source slice (PARTIAL; FOCUSED SOURCE VALIDATION PASS)

The application-owned CogVideoX Diffusers Driver is registered in the sole Backend video execution composition and is limited to CogVideoX T2V, prompt-only `text_to_video`, Safetensors and Linux x86_64 generic CUDA. The baseline Driver/composition slice and follow-up non-Safetensors primary-artifact rejection guard have passed **43 focused unittests**, scoped Ruff, targeted compileall and root `git diff --check` on the tested `main` revision (`c06cc86395470553d494d634cda31ca0b7fd05df`).

The Wan-specific generation API is not yet migrated for CogVideoX. Request-owned Chat asset creation, progress and Chat response integration remain open. The repository still lacks accepted exact CogVideoX model revision/package-manifest evidence and an active signed Diffusers Runtime closure/probe for the declared host. Real CUDA inference and decoded-frame/visual/provenance acceptance are also open. No CogVideoX production support is advertised. See `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 focused Backend validation PASS

Developer-local validation accepted the focused Wan Driver/API migration source slice on source revision `be6bffea8352a93cf55c7de9b16ccd47875a2bf3`: **115/115 focused unittests passed** (2.618s), scoped Ruff is clean after the final exact Ruff import-spacing correction, `python -m compileall -q .`, `git diff --check` and `git show --check` completed without diagnostics. The final Ruff-only commit is `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0`. Batch D / UVG-06 focused Backend source validation is closed. This does not qualify a production Runtime/Driver, actual device/accelerator, real inference or UVG-09 full Provider/API/Chat generalization. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — ADR-144 Batch D / UVG-06 validation correction checkpoint (RERUN PENDING)

The initial developer-local focused regression suite reported **115 tests, 4 failures and 19 errors**. Corrective source commits are now on main: aa96cf355aac4baa1ef38c901f949e4417cfd092, cf0faf1d47fd0673519633a3c109389cf130006e and ec3e9269633486a0a379fb93e5a2f6bee4256929. Batch D remains OPEN until the same local suite passes; this does not establish production Runtime/Driver qualification or real inference. Detailed evidence: docs/history/VALIDATION_LOG.md.

The root context remains an index; detailed implementation and validation history belongs in the linked roadmap, ADR, contract and validation log.

---

## 2026-12-11 — UVG Batch C / ADR-144 Runtime, host and compute resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION QUALIFICATION OPEN)

Batch C / UVG-05 now has developer-reported local macOS validation accepted at exact source HEAD `2965b8e903ebe1063150cc4f74b31d6ae1ebb8e0`: 117 focused Backend unittests passed; targeted Ruff reported `All checks passed!`; targeted compileall, `git diff --check` and `git show --check` completed without diagnostics. The resolver reuses the existing Managed Runtime registry, signed-catalog installed-closure resolver, exact-record-bound probe callbacks and sole application-owned `VideoGenerationExecutionRegistry`. It validates exact Runtime/manifest/closure/host identity and Driver-declared Runtime/compute requirements; non-CPU backends require exact probe evidence. Regression coverage confirms unexpected programming errors propagate, and the Metal fixture directory is isolated. Together with the accepted UVG-04 evidence, this accepts the focused Batch C Backend source-validation gate.

This does **not** qualify a production video Runtime or Driver, CUDA/Metal/ANE backend, actual device, model family, production route, or real model inference. The current UMRMP inventory has no accepted video Runtime identity; actual device selection remains `unverified`. Production Driver qualification, family route migration and full ADR-144 acceptance remain open. The local `git status --short` also reported generated/modified data and artifacts; these were left untouched and uncommitted. Exact evidence: `docs/history/VALIDATION_LOG.md`.

The root context remains an index; detailed implementation and validation history belongs in the linked roadmap, ADR, contract and validation log.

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

## 2026-12-11 — Computer Use observation authorization diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted observation consumer now preserves the bounded authorization error codes emitted by the TaskPostconditionManifest resolver instead of collapsing them into `tool_call_rejected`. Added regressions for the resolver-code allowlist and for an unverifiable/empty task manifest. This is diagnostic-only: the manifest remains authoritative, AX observation remains blocked when no application target is authorized, and no OCR, Action, or execution permission is added. Source commit: `022cbdcf340ab39ec5b227c7bcb318b632762f9f`. Developer-local Backend validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — UVG Batch B Driver observability correction (FOCUSED SOURCE VALIDATION PASS; COMPOSITION OPEN)

Corrected the Driver lifecycle telemetry contract: `VideoRuntimeEvent` and its emitter now accept a dedicated validated optional `driver_id`, and registry dispatch/completion telemetry preserves the selected Driver identity. Added focused observability and registry assertions; removed the execution-contract trailing whitespace. Commits: `074a1be6ea3f5c1652dad9c5f7fe8e3aac27ae7b`, `450af2b0b3bc81f51cd1e5bfd0294c10b8a61a35`, `27f0f3c9f532c2414c38f1355bf3ceef3996ab5b`, `7c6cc913762a9cd6881b27d4b721fd91a7214da4`, `88c7610d2056afc513ad197962800b4bad3a570a`. Developer-local validation at source HEAD 2cf1121af137112ac90bffe63bab61897b9a936d passed 24 focused unittests, Ruff, targeted compileall and repository-root diff-check. This validates the Driver contract/registry/observability source slice only; Batch B remains PARTIAL because application composition does not instantiate/register this registry. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — UVG Batch B Driver architecture (FOCUSED BACKEND VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

UVG-03 now has an immutable application-owned Driver descriptor and deterministic resolution in the existing `VideoGenerationExecutionRegistry`. The registry supports multiple distinct Drivers per exact Runtime ID, rejects duplicate Driver IDs and ambiguous matches, and validates exact Driver/model/Runtime/host/artifact provenance on results. `backend/main.py` owns one `VideoGenerationExecutionComposition`, exposes its sole registry and trusted pre-startup registration hook, and seals registration at FastAPI lifespan startup. Developer-local validation of the complete focused Backend composition/contract/cross-model/observability suite passed 28 tests, targeted Ruff, compileall and diff checks at `a9e41e3c1f094dc77df9419ddc54a504631a59c0`. No production Driver is registered, no Wan/CogVideoX/API/Provider/Chat route is migrated, and no additional model family is enabled. Exact evidence is in `docs/history/VALIDATION_LOG.md`. The Driver architecture is ADR-144; ADR-145 remains the existing resource-aware video scheduler decision.

---

## 2026-12-11 — UVG Batch A focused source-contract validation PASS (PRODUCTION INTEGRATION OPEN)

The repository inventory and canonical video package/capability foundation are present on `main`. Developer-reported local validation at `996db5976dea1b5a9b241fd9a7b4a20d67d836ae` passed 30 focused tests, Ruff, targeted compileall and repository-root diff-check. This accepts the Batch A source-contract slice only; production readiness/dispatch integration and real model inference remain open. The Wan-specific Provider/API route remains unchanged; CogVideoX/ComfyUI video are not enabled. The universal model-family Driver decision is ADR-144; ADR-145 remains the existing video resource-aware scheduling decision. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — Runtime resolver compile correction (LOCAL RERUN PENDING)

Developer-reported macOS Flutter output found a Dart compile error: a local `RegExp` factory invocation was incorrectly declared `const`. The resolver now uses `final`; the unused model-ID snapshot and `importedModels` locals were also removed. The focused widget test did not reach test execution, and analyzer reported 183 total issues including the two compile errors. Local focused rerun and analyzer confirmation remain pending; no PASS is claimed. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — macOS PyInstaller FFmpeg Mach-O preservation (SOURCE COMMITTED; LOCAL BUILD VALIDATION PENDING)

Developer-provided macOS arm64 evidence isolated the packaged FFmpeg digest mismatch to PyInstaller's Mach-O processing: the source wheel executable was 52,070,376 bytes with SHA-256 `591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e`; the collected output was 51,767,824 bytes with SHA-256 `680401726d18226a9ec60fb4a664968b8659945903fc96f6d933a7a101d1b324`. The output also had a rewritten Mach-O identifier and CodeDirectory. The packaging script now validates the wheel-provided source executable before PyInstaller, restores that exact executable after collection, and requires byte-for-byte equality plus the existing pinned SHA-256 check. Runtime integrity enforcement is unchanged.

Source commit: `adf04a937269db710f655c43ebdce660f1ce4b33`. Developer-local macOS Debug build, packaged FFmpeg digest verification, runtime encoder smoke and full app launch remain pending. No PASS is claimed.

## 2026-12-10 — Desktop video progress semantics test API correction (LOCAL RERUN PENDING)

The focused test's Flutter compile failure was caused by reading container and excludeSemantics from SemanticsProperties. The test now reads these flags from the Semantics widget itself and retains the exact progress-label assertion. Test commit: 8dd23c5dae13671fa8d5fccfb2bdf02f5c418859. Local focused rerun remains pending; no PASS is claimed. See docs/history/VALIDATION_LOG.md.
## 2026-12-10 — Desktop video progress semantics source correction (LOCAL RERUN PENDING)

The developer-reported rerun after `839d3c89d56eb5043a33db7d3d5a394f5848b94d` still failed the conversation timeline video progress semantics assertion; enabling the semantics owner in the test was not sufficient. The production frame now exposes a dedicated semantics container and excludes decorative descendants. Source commit: `86da189bd55db4d7c1be025cf0b83064dd2b5cf2`. Focused local rerun remains pending; no PASS is claimed. Evidence and next command: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — VG-02.8 focused Backend validation accepted

- Developer-reported local macOS validation: 66 focused Backend tests passed, including all three managed FFmpeg output profiles.
- H.264 limited-range normalization now passes the strict High / yuv420p / 8-bit smoke verification.
- Targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics.
- Desktop Flutter validation, packaged-app verification, model-backed visual-quality acceptance and FFmpeg supply-chain/legal release gates remain open.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — VG-02.8 H.264 range-normalization follow-up (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The latest developer-local diagnostic showed H.264 High output but yuvj420p(pc, ...), caused by full-range MJPEG source propagation. The H.264 target now normalizes to limited-range TV and explicitly selects yuv420p; a focused argument-contract regression was added. The strict High / yuv420p / 8-bit output gate remains unchanged. Local focused tests, Ruff, compileall and diff-check are pending; no PASS is claimed.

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

---

## 2026-12-10 — Inline video preflight bounded-layout correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The inline Flutter video preflight panel now derives its form scroll height from available vertical constraints, preserving the fixed header and Cancel/Confirm action area. Added bounded 760 × 560 viewport widget regressions for both actions, including a no-layout-exception assertion. Source commit: `50f37637558bc86b225f4beff8c22f3af895fc25`; test commit: `d1605d533086e7bacaf87849cdad103bba1bcae2`. Local Flutter widget tests and analyzer remain pending; no validation PASS is claimed. See `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — VG-02.8 managed multi-format video output (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Chat video request now carries an explicit output container/codec contract. Default is MP4/H.264 8-bit; MP4 supports H.264 or H.265 Main10 10-bit; AVI supports MJPEG 8-bit only. The inline Flutter preflight panel enforces this pairing and locks AVI to MJPEG. Backend converts adapter-native output through a shared managed FFmpeg boundary before asset registration, verifies the actual container/timing/codec/pixel format, and rejects conversion failures without registering an asset. Desktop asset retrieval and Save/Open now accept the actual MP4 or AVI extension.

The managed runtime is pinned to imageio-ffmpeg 0.8.1 / FFmpeg 9.0 for macOS arm64, verifies the executable SHA-256 and version, ignores system PATH and environment overrides, and is collected into the PyInstaller Backend bundle. Conversion uses argument-vector process launch (no shell), a 300-second timeout, scheduler-derived thread budget, bounded output capture, process-group cancellation/reaping, private temporary storage and a 256 MiB output ceiling. H.265 is accepted only when libx265 is present and the final stream reports Main 10 / yuv420p10le.

Supply-chain/release gate: the package wheel has PyPI publishing provenance, but the pinned macOS arm64 executable's upstream source entry has no upstream checksum/signature published. The executable digest is pinned and checked at runtime, but this does not independently establish the upstream publisher's identity. The FFmpeg build's exact GPL/LGPL configuration and corresponding source offer also require review before distributing the bundled binary. Do not treat this batch as release/legal acceptance.

Local Backend tests, Flutter tests/analyzer, macOS arm64 real-encoder smoke tests and packaged-app verification remain pending. See ADR-124, the video output contracts, docs/history/VALIDATION_LOG.md and the VG-02.D roadmap amendment.

---

## 2026-12-10 — Desktop inline video preflight analyzer correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported results: Backend focused suite 118 passed + 25 subtests, Ruff/compileall/diff-check clean; focused native inference Flutter suite 139 passed. flutter analyze reported 202 issues, including compile-time errors from video preflight state being referenced inside StatelessWidget AgentHome and an incorrect async return type in its widget-test helper. Corrected on main: stateful panel creation now belongs to the parent State and is passed into AgentHome as a widget; test helper signature now reflects its returned closure. Commits: 39dd778c22a2c6c15c028d0762f945fe7a209caa, e40faf7e5ac3a2c856f2b07253f74aab43752f7f. Focused preflight widget test and analyzer rerun are pending; Desktop analyzer is not yet accepted. See docs/history/VALIDATION_LOG.md.



## 2026-12-10 — VG-02.7 video generation progress and Chat animation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Video generation now has a request/conversation-bound progress endpoint fed by explicit step counters from the managed Wan CLI. Chat shows the image-inspired dot matrix with a dedicated palette transitioning every three seconds and the same in-frame percentage pill. Backend/Flutter focused validation and macOS visual QA remain pending; see `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.
## 2026-12-10 — CU-J.2 Swift helper working-directory isolation: LOCAL SOURCE VALIDATION PASS (RUNTIME ACCEPTANCE OPEN)

Developer-reported local validation after fast-forward pull from `5710d427e` to abbreviated revision `e0d65cacb`: focused pytest **118 passed, 25 subtests passed** in 3.72s; Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning was emitted. The complete tested local HEAD SHA was not supplied. The focused Backend source/regression slice is accepted; macOS Apple Vision SDK/runtime smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains **PARTIAL**. Exact commands/evidence are in `docs/history/VALIDATION_LOG.md`.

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

Backend OCR normalization now enforces the shared 32 KiB text budget using UTF-8 encoded bytes, including newline separators, rather than Python character count. Added multibyte regressions for over-budget rejection and exact 32 KiB acceptance. This closes a Desktop/Backend accounting mismatch while preserving redaction, consent, one-shot evidence ownership, untrusted OCR classification and AX-only locator authority.

Source commits: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; regression commit: `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`. Local Backend pytest/Ruff/compileall/diff-check are pending. CU-J.2 remains partial pending these checks plus non-sensitive macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance.

## 2026-12-10 — CU-J.2 latest Desktop local validation

Developer-reported after fast-forward pull to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`:
- `flutter test test/native_inference_service_test.dart`: **138 tests passed**.
- `flutter test`: **870 tests passed**.
- `flutter analyze`: **176 info-level issues**, with no warning/error reported in the supplied output.
- Dart formatting is not an acceptance gate per developer preference.

This accepts the Desktop focused and full Flutter test gates for the pulled revision. It does not establish macOS Apple Vision helper runtime behavior or the full Desktop/Backend integration path; both remain open.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Desktop now enforces the local OCR 32 KiB limit using UTF-8 encoded bytes, not Dart UTF-16 code-unit count. The combined 100,000-byte prompt budget is also measured in UTF-8 bytes. Added multibyte regression coverage for over-limit rejection and exact 32 KiB acceptance. This preserves the existing untrusted OCR / AX-only locator boundary and does not change consent or Action authority.

Source commit: `557dc9de8fa61e352293808960283990dfb6edc2`; regression commit: `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`. Developer-local Flutter validation is pending. Per developer preference, Dart formatting is not an acceptance gate. macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance remain open; CU-J.2 remains partial.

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

Post-pull pytest collection found an indentation error in the duplicate OCR API regression; the test is corrected on main in `7e23593f20af129043d7f33cd84b7c56c888be7c`. The attempt did not execute the test suite. Rerun focused pytest, Ruff, compileall and root diff-check; no PASS is claimed.

## 2026-12-10 — CU-J.2 Backend validation correction (LOCAL RERUN PENDING)

The latest focused local Backend run reported 89 passed, 1 failed and 25 subtests passed. The duplicate OCR regression's second request was outside the patch context; the test now performs both requests under the same mocks. One Ruff import-order finding and two roadmap trailing-whitespace findings were also corrected on main. Targeted compileall completed without diagnostics. Rerun focused pytest, Ruff, compileall and root diff-check before accepting this slice. CU-J.2 remains partial.

## 2026-12-10 — VG-02.E Cross-Model Acceptance (FOCUSED LOCAL CHECKS PASS; ROOT DIFF-CHECK PENDING)

Added `backend/tests/test_video_cross_model_acceptance.py` and the VG-02.E acceptance contract/roadmap. Fixture drivers exercise distinct Wan 2.2 TI2V and CogVideoX T2V model identities, artifact formats, Runtime IDs and host tuples through the VG-02.A execution registry and VG-02.C benchmark ledger. The matrix checks exact allowlist/host matching, one-shot execution, result provenance and rejects cross-host metric comparison. Fixtures do not run real model weights or prove Runtime/device readiness.

Current production boundaries remain unchanged: Wan's Chat path is stable-diffusion.cpp on macOS arm64 CPU; CogVideoX's adapter is Diffusers on Linux x86_64 CUDA and is not Chat-asset integrated; ComfyUI remains T2I-only. Real model inference, complete-clip human review, MP4 visual decoding and hardware/resource evidence remain OPEN. Developer-local targeted Ruff passed, all 22 focused unittests passed, and targeted compileall completed without diagnostics. Repository-root diff-check remains pending. See `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md` and `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`.

## 2026-12-10 — VG-02.D focused local validation ACCEPTED

Developer-local validation after fast-forward pull to revision `51d6c2335`: targeted Ruff passed; all 62 focused unittests passed; targeted compileall and repository-root diff-check completed without diagnostics. The Wan one-second deadline message was non-failing. This accepts the focused source/regression slice only; MP4 frame decode, visual quality and real model/hardware acceptance remain separate. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Desktop test pass (ANALYZER AND FORMAT FOLLOW-UP PENDING)

Developer-local focused Operation service tests and full Flutter suite passed; full suite reported 865 tests passing. `flutter analyze` reported 182 issues (180 info, 2 warnings). Removed the incorrect `@visibleForTesting` annotation from the production-used response image embedding method and a redundant test import. The reported `dart format --output=none --set-exit-if-changed` detected a formatting difference but did not write changes; format remains pending. Source commits: 13d83614a957240e3aad32c005fc91460b7f8fb6, 66607a953552d4f81313f27e342956d54af05537. Rerun Desktop format, tests and analyzer after pulling. CU-J.2 remains partial pending these reruns plus macOS OCR runtime/integration acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Desktop consent payload regression correction (LOCAL RERUN PENDING)

The Visual Capture Operation-decision test now asserts the default-off `visual_local_ocr_consent: false` field, matching the current Desktop service request contract. Production consent behavior is unchanged. Test commit: `3b0d6aa9664aecaba0cca708f9afd03a8ce9c0d6`. The developer's supplied full Flutter run had one failure at this stale expectation; `flutter analyze` reported 182 issues and remains non-clean. Format result was not included. Validation Log: `docs/history/VALIDATION_LOG.md`. CU-J.2 remains partial pending local Desktop rerun and macOS OCR runtime/integration acceptance.

## 2026-12-10 — VG-02.D Multi-Format Output Inspection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/video_output_inspector.py` as the shared format-dispatch boundary for AVI/MJPEG and MP4/ISO-BMFF. The existing Wan AVI adapter now uses the common inspector while retaining decoded-frame diagnostics. The Diffusers/CogVideoX adapter inspects actual MP4 container/sample timing metadata and validates output dimensions, frame count and FPS against the request instead of echoing request metadata. The transient asset manager accepts only explicit AVI/MP4 media types and signatures while preserving ownership and quotas. API inspection types can represent metadata-only decode status and unavailable pixel metrics. MP4 is not frame-decoded: decoded-frame and visual statistics remain explicitly unavailable. WebM, fragmented MP4, MOV-only brands and audio inspection are not supported.

Roadmap: `docs/roadmap/VG-02D_MULTI_FORMAT_OUTPUT_INSPECTION.md`. Contract: `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`. Validation Log: `docs/history/VALIDATION_LOG.md`. Developer-local validation initially exposed MP4 binary-fixture and Ruff import-order issues; these were corrected in commits `fcd5678b7f5944ae5159e99ab3d9086c0ee5db73`, `95752adc18015e86ad7ad251c0ad55aebe81b8f0`, `107f220893e93f4c9f0b93d9fa94bbf78f7fd70d` and earlier fixture corrections `b2b4237bc8a5e963731fd89aaca8a1a51f1109b5`, `d1a59fd69ca189a9b9a763e6d860e40141521f91`, `f2a20b43fab7b570b352436dd3d07b2ef851652d`, `7a885a2193751aec0d75b8932d83327fe0b299b7`, `9008ab314eaf764a7f5871030cb591e50700ac42`. Final developer-local rerun after fast-forward pull to revision `51d6c2335` passed Ruff, all 62 focused unittests, targeted compileall and repository-root `git diff --check e521bd0d27c5df237ccba6da251d708c46b7dda7..HEAD`. The Wan one-second deadline message was non-failing; unittest ended with `OK`. Focused source/regression validation is ACCEPTED. MP4 remains metadata/timing-only; frame decode, visual quality, real model-backed generation and hardware qualification are separate gates.

## 2026-12-10 — CU-J.2 Desktop macOS signing correction (LOCAL RERUN PENDING)

The developer's first Desktop validation run reported 2 Flutter test failures; the supplied output identifies a missing `MYAGENT_MACOS_SIGNING_IDENTITY = -` default in Runner's AppInfo config. Restored the default ad-hoc identity and empty Team setting, and included the optional ignored `LocalSigning.xcconfig` at target-config scope so local signing overrides can be applied to the target. Source commit: `4dbd65124430f823bdc207e444cc380cf710c9ae`. The run also reported 182 analyzer issues; the second test failure's stack trace and a conclusive format result were not present in the submitted output. Desktop format/test/analyze rerun and macOS OCR runtime smoke acceptance remain pending; CU-J.2 remains partial. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — VG-02.C validation-driven correction (LOCAL RERUN PENDING)

The developer's focused validation reported Ruff TRY004 for a non-string metric name and a test failure caused by assuming the first comparison delta must be `frame_count`. The metric constructor now raises TypeError for an invalid name type. The test asserts membership of the shared `frame_count` metric instead of relying on an undocumented tuple order, and a dedicated invalid-type regression was added. Changes are committed on `main`: `617207da953711dc96a07aef8e82c50fc50ee860` and `7e6da370ed8c81442c551be5b4076094e9f5b399`. Developer-local Ruff, focused unittest, compileall and repository-root diff-check must be rerun; no post-fix PASS is claimed. VG-02.C remains pending local validation.

## 2026-12-10 — CU-J.2 follow-up test repair (LOCAL RERUN PENDING)

The developer's post-correction rerun exposed a regression introduced during lint cleanup: an assignment used by `test_action_admission_is_durable_and_idempotent` had been removed instead of the unused assignment in a separate test. The durable-admission test now retains `first = self.admit()`; the unrelated unused assignment is removed from the scope-mismatch test, and the long operation-model import is formatted as a parenthesized block. Source commit: `4d303f2e9858008a22c64440d74d6da7e9a3b31c`. Rerun focused pytest, Ruff and compileall before claiming PASS. Previous post-fix attempt: 1 failed, 73 passed, 21 subtests passed; Ruff reported 5 findings (I001 and four F821/F841 name findings). CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Backend validation-driven correction (POST-FIX VALIDATION PENDING)

Developer-local validation exposed one stale regression expectation and eight Ruff findings. The multi-application test attempted to construct an Operation that the canonical model correctly rejects before approval; the test now asserts the single-application contract directly while retaining the missing-capture-consent rejection case. Approval-store lint fixes use `datetime.UTC`, `ClassVar`, and `TypeError` for invalid object types; test lint fixes remove unused assignments and combine context managers. Correction commits: `62d7d270f10638332d6d458c8f71ca0c1a128bad`, `da9efe2713b106c45f3b2c54f32bc74c61cd11b1`, `f0951697093b4872580853a0bb925a097db46d01`.

The developer must rerun the focused pytest, Ruff and compileall commands below. The previous run had 1 failure, 73 passed and 21 subtests passed; Ruff reported 8 errors. Compileall produced no diagnostics. No post-fix PASS is claimed. CU-J.2 remains partial pending Backend/Desktop local validation, Swift type-check and macOS OCR smoke acceptance.

## VG-02.C — Universal Benchmark Framework (ACCEPTED — FOCUSED LOCAL VALIDATION COMPLETE)

Implementation: `backend/agent/inference/video_benchmark_framework.py` (source commit `67170ac440f1daeb013fd715a3fcaa2ac1e7b38b`); focused regression suite `backend/tests/test_video_benchmark_framework.py` (latest test commit `0768a81c3b763924ea5eda24cc81fadb28cc43bc`). Contract: `docs/protocols/VIDEO_BENCHMARK_FRAMEWORK_CONTRACT.md`; roadmap: `docs/roadmap/VG-02C_UNIVERSAL_BENCHMARK_FRAMEWORK.md`.

The framework runs fixed repetitions sequentially through a caller-supplied trusted executor, records immutable prompt-hash/scenario/host/subject identity, validates exact Runtime/model result provenance, stores stable failure/cancellation codes, and keeps a bounded in-memory ledger. Typed metrics distinguish unavailable from zero; summaries expose min/median/max; comparisons require identical host, app commit and scenario. It does not persist data, choose models, enable accelerators, migrate Wan Chat or claim real model/hardware quality.

**Validation:** developer-local Ruff, 12 focused unittests, compileall and root diff-check passed. Focused source/regression validation is accepted; real model/hardware evidence remains separate.

### VG-02.B Ruff correction (POST-FIX VALIDATION PENDING)

Developer-local Ruff reported UP017 and BLE001 in the event emitter. The timestamp now uses `datetime.UTC`; the intentional broad catch around the optional observer is explicitly documented with a targeted BLE001 suppression because the observability contract requires arbitrary sink failures not to affect inference. Source commit: `66fe653cf767f0fda51b19f9e334f55258e8542b`. Focused Ruff, unittest, compileall and root diff-check must be rerun; no post-fix PASS is claimed.

### VG-02.B follow-up instrumentation/test refinement

Execution-registry driver-resolution failures now emit the same stable failure event before dispatch; the focused execution-contract test asserts the dispatch/completion event sequence. Test imports were normalized. Follow-up commits: `0184f1e8ac3c04f5aa86064b4b69ce2982cacd54`, `5a092d44940c56bb19156d89d44d2796e2727d1f`, `7abb367d47085e5bc0db1d210af6a0c432e56a9f`. Developer-local Ruff, focused unittests, compileall and root diff-check remain pending.

## 2026-12-10 — VG-02.B Unified Runtime Observability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a bounded, engine-neutral lifecycle event contract for video Runtime execution. Events correlate request/runtime/model identity, use stable dispatch/completion/failure/cancellation names, enforce an allowlist of operational attributes, and exclude prompts, filesystem paths, command arguments, raw CLI output, secrets and media bytes. A thread-safe in-memory ring recorder provides request filtering and eviction accounting; observer delivery is best-effort. The VG-02.A execution registry now emits dispatch, completion, failure, timeout and cancellation events without changing one-shot/no-fallback semantics. Source commits: 834a2639a1aa3ba54284957405bc2584eb256390, bb0f0cb6cb4d62a43361cd92d208cdbaad510172, b23a1e4873ab6221f8eba0d02c15db8ed847405b, 7b23f6b64eb3ba9f5845130b8a408f0b9b82bba3, 56c6b71bb985b840bbb52bf71edfed51b7bef6ac. Developer-local Ruff, focused unittests, compileall and repository-root diff-check are pending. The existing Wan Chat route remains on its engine-specific scheduler/adapter path; VG-02.6 output inspection remains separate and unchanged. See docs/roadmap/VG-02B_UNIFIED_RUNTIME_OBSERVABILITY.md and docs/protocols/VIDEO_RUNTIME_OBSERVABILITY_CONTRACT.md.

## 2026-12-10 — CU-J.2 local OCR consent/route integration source committed (LOCAL VALIDATION PENDING)

CU-J.2 now connects the fixed Apple Vision OCR adapter to the existing per-Operation consent and visual-evidence lifecycle. Desktop offers a separate default-off local OCR consent only for the original local Ollama Provider; Backend persists exact Operation/Request/Conversation/proposal-digest/Provider/Model/destination binding and exposes an authenticated per-Operation route that verifies capture consent, OCR consent, active Request/Operation, enabled local Provider, exact evidence ownership and Operation deadline. ProcessManager enforces cancellation/deadline. OCR text is bounded, redacted, untrusted, ephemeral to the current Desktop run, and supplied only to the same local Ollama model; OCR consent never sends screenshot bytes or text to remote/API Providers. Existing local image inference remains separately consented. Backend and Desktop regression source is committed through `074df5aac671bd577da82bfd212406179cf8250b`. Local Backend pytest/Ruff/compileall, Desktop format/test/analyze, Swift type-check and macOS non-sensitive OCR smoke validation are pending. CU-J.2 remains partial; no acceptance PASS is claimed.

## 2026-12-10 — CU-J.2 validation-driven local OCR corrections (POST-FIX VALIDATION PENDING)

Developer-local output identified an OCR redaction-state bug: a value containing `secret` was incorrectly treated as another sensitive label, extending redaction to a later unrelated line. The matcher now requires an end-of-line or colon label terminator; Ruff-reported test context and adapter import issues were also corrected. Commits: `576165d326fc5c5cfcd9e79c92074aa771dcf221`, `66d3fc51ee9ee6886a83cd8662c1e4bebda7c38f`, `6f947481c149bf292bb88ae62e297d7626a4d76f`, `482c5464d76e63daedb467174bda1ac27c931a91`, `74a8b9101553fe122a373450ee87b51e46752659`. The focused test, Ruff and compileall commands need a post-fix rerun. No PASS is claimed. CU-J.2 remains partial pending consent/route integration and macOS runtime validation.

## 2026-12-10 — VG-02.6 output inspection and observability (ACCEPTED — LOCAL VALIDATION COMPLETE)

The VG-02.6 focused Backend source/regression slice has passed developer-local validation on revision `482c5464d76e63daedb467174bda1ac27c931a91`: 52 focused unittests passed, Ruff passed on all eight implementation/test files, targeted compileall completed without diagnostics, and repository-root `git diff --check d7270c0d8f35b83ad4dba316b82d00772f4b6215..HEAD` completed without diagnostics. The timeout regression emitted its expected one-second Wan deadline message; the suite still completed with `OK`. The worker cancellation cleanup Ruff correction is included in the validated revision. This closes the focused local code-validation gate only. Real Wan model-backed generation, human visual review, M-series latency/memory/thermal benchmarks and verified actual backend/device selection remain unvalidated/open. See `docs/history/VALIDATION_LOG.md` and `docs/video-generation/VG-02.6_OUTPUT_QUALITY_AND_BENCHMARK.md`.
## 2026-12-10 — CU-J.2 bounded local OCR source slice (INTEGRATION / LOCAL VALIDATION PENDING)

CU-J.2 now has a committed, bounded local Apple Vision OCR source slice: a fixed Swift Vision helper, a typed Python adapter, exact-destination `local_ocr` consent validation, ProcessManager execution, bounded normalized text/geometry, sensitive-text redaction and untrusted-observation labeling. It does not add Action authority or image disclosure. Existing API Vision and local Ollama adapters remain unchanged. Desktop consent issuance and the per-Operation route are not yet wired, and developer-local pytest/Ruff/compileall plus Swift/macOS runtime validation remain pending. This is partial implementation, not CU-J.2 acceptance. See `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` and `docs/computer-use/CU-J2_LOCAL_OCR_IMPLEMENTATION.md`.

## 2026-12-10 — VG-02.5 scheduler lint and diff-check correction

The scheduler regression now uses one parenthesized `with` statement for both monitor patches and the expected admission exception, resolving the developer-reported Ruff SIM117 finding without changing test intent. The reported trailing whitespace in the VG-02.5 Validation Log source-commit line was removed. Test correction: `841ca41a3f1c8cf29eacb9cead87fa9d7517fec3`; Validation Log correction: `dda59acf5355fe5cd1497abdbf15a2b765900d97`; Changelog update: `86b61cef4a7e8d1e515cfaa06e5cc1e4ef4687fd`. Developer-local post-correction Ruff, scheduler unittest, compileall and root diff-check are pending; no post-fix PASS is claimed.

## 2026-12-09 — VG-02.5 resource-monitor race correction

The video scheduler now awaits completed in-flight memory/thermal monitor tasks before returning a simultaneously completed operation result. This prevents resource-pressure exceptions from being masked by near-simultaneous operation success; unexpected normal monitor exit is treated as a lifecycle failure. Added a focused scheduler regression. Source commit 86525f08706fe5173a6426f399f0dbe783d67251; test commit a0ce859b7c2a5ccfe4b69eb959c94b19cb7e6125. Local Ruff, scheduler unittest, compileall and root diff-check are pending. Execution remains single-process serial CLI; independent stages and accelerator routes remain unqualified.

## 2026-12-09 — VG-02.5 cancellation regression validation complete

Developer-reported local macOS validation now includes Ruff PASS, 12 focused adapter unittests PASS, targeted compileall PASS and root `git diff --check 9a127fb60f16e0c8d114c7f351d3589a26e69603..HEAD` PASS (no diagnostics). Exact local HEAD was not supplied. This closes the focused adapter cancellation/process-cleanup validation only; independent stages, durable artifacts, real inference and accelerator/hardware qualification remain open. See the VG-02.5 roadmap and Validation Log.

## 2026-12-09 — CU-J.1 Ruff correction source update

The Ruff findings from the developer's focused CU-J.1 run have been corrected on main. Source commits: VisualEvidenceStore `61bbbf954a6bb7b99ec2d545d07f2b41bcf574bf`; approvals API `53efa3862c45805fc9180bea6c48083a2cc277b7`; focused tests `9705d60101f3b5b87f24d847766a14e13bc85cc5`. The focused pytest result of 46 passed predates these edits. Post-correction local pytest, Ruff, compileall and repository-root diff-check are pending; no new PASS is claimed. Fail-closed Computer Use consent, ownership and execution boundaries remain unchanged. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-12-09 — VG-02.5 cancellation regression validation update

Developer-reported macOS results: Ruff PASS; focused stable-diffusion.cpp adapter unittest PASS (12 tests); targeted compileall PASS. Root diff-check remains pending because the base revision in the command was mistyped; see Validation Log for the exact corrected command and SHA. This validation is limited to adapter cancellation/process cleanup.

## 2026-12-09 — VG-02.5 generation cancellation cleanup regression

Added a POSIX adapter regression for cancelling an active CLI generation, asserting process exit and request-scoped temporary-directory cleanup. Runtime behavior is unchanged; local Ruff, focused adapter tests, compileall and root diff-check are pending. Independent stage invocation and durable artifact handoff remain blocked on an engine with source-supported stage-level entry points.

## 2026-12-09 — VG-02.5 execution-topology API contract validation PASS

Developer-reported macOS validation on the pulled main: API Ruff PASS; 25 focused video-generation API unittests PASS; targeted compileall PASS; root diff-check from 8bf330fa5..HEAD PASS. This validates the typed execution-topology capability contract and API regression suite. Independent stage processes, durable artifact handoff, real Wan inference and Metal/ANE/hardware qualification remain unimplemented or unverified. See the VG-02.5 roadmap and Validation Log.

## 2026-12-09 — VG-02.5 execution topology API disclosure

The video capabilities API now reports the current execution boundary as `single_process_serial_cli`; independent stage processes and durable stage-artifact handoff are explicitly disabled, with cancellation scoped to the generation process group. This is a typed capability disclosure plus API regression, not independent stage execution. Local validation is pending. See the VG-02.5 roadmap, Video Generation Runtime and Chat Contract, ADR-124 and Validation Log.

## 2026-12-09 — VG-02.5 adapter regression validation PASS

Developer-reported macOS validation on `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`: focused adapter Ruff PASS; 11 adapter unittests PASS; targeted compileall PASS; root diff-check PASS. The one-second Wan deadline warning came from the expected timeout regression. The adapter rejects Metal/ANE at all six mapped stages and malformed/noncanonical plans. Real Wan generation, independent stage processes, Metal/ANE qualification and hardware thermal/memory acceptance remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — VG-02.5 adapter qualification regression expansion

The adapter regression matrix now attempts Metal and ANE placement at every mapped pipeline stage and verifies fail-closed rejection of malformed, incomplete, reordered and duplicate stage plans before CLI launch. Runtime remains CPU-only. Developer-reported Ruff and 10 adapter unittests passed on the preceding revision; the expanded test suite needs a fresh local rerun. Compileall emitted no reported diagnostics but its exit code was not supplied; root diff-check output/exit code was not included. See the latest VG-02.5 entry in `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — VG-02.5 adapter-side CPU-only qualification guard

The stable-diffusion.cpp video adapter now independently rejects any non-CPU stage plan before launching the managed CLI. A caller-supplied typed plan cannot authorize Metal/ANE while the registered Runtime is CPU-only. Regression coverage includes Metal and ANE at model-load parameter residency and denoising. Source/docs are committed on main; local Ruff, focused adapter unittest, compileall and root diff-check remain pending. No accelerator route or real model/hardware acceptance is claimed. See ADR-124, the Video Generation Runtime and Chat Contract, roadmap and Validation Log.

---

## 2026-12-09 — CU-J.0 repository diff-check PASS

The developer pulled the latest `main` (`Already up to date`) and reran `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD`; it emitted no diagnostics and `echo $?` returned `0`. The documentation whitespace correction is verified locally. This closes only the diff-check item; it does not change the separate source/runtime/hardware acceptance status. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-09 — CU-J.0 validation result and whitespace correction (DIFF-CHECK RERUN PENDING)

Developer-local output: planner Ruff PASS, 15/15 unit tests PASS, compileall produced no diagnostics; root diff-check reported trailing whitespace in five CU-J.0 documentation/context files. Replaced those metadata hard breaks with explicit Markdown backslash hard breaks on main. The developer only needs to rerun the root diff-check; no post-fix PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---


## 2026-12-09 — CU-J.0 SOURCE RECONCILIATION COMPLETE (LOCAL VALIDATION PENDING)

CU-J.0 froze the current Computer Use source/contract boundaries and corrected one source mismatch. It distinguishes the ADR-080 Provider Tool surface (AX-only observe_application; one-action launch/focus propose_operation) from the existing per-Operation Chat/Approval API (one-shot ScreenCaptureKit/TCC capture, VisualEvidenceStore, separate Vision consent/processing, Action admission/execution). Existing components remain canonical; no parallel Computer Use runtime is permitted.

ADR-073 remains text-only by default; ADR-080 Decision 7 is the narrow consented visual exception. The Operation model now enforces exactly one application target even with an explicit action_plan. Source commit: a5eb5d13e19136d0f246aa59bbda968c2503fbc3; regression commit: cb26ee1959e55639e8b875708ee4db5e83e949f2.

**Detailed source/test inventory:** docs/computer-use/CU-J_SOURCE_RECONCILIATION.md. \
**Task roadmap:** docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md. \
**Status:** source/regression committed; developer-local pytest/Ruff/compile validation pending; CU-J.1–CU-J.8 planned. No new visual or input Action is enabled.

---
## 2026-12-09 — VG-02.5 planner lint and diff-check corrections (LOCAL RERUN PENDING)

Developer-local output reported 15/15 planner tests passing and compileall without diagnostics, but Ruff SIM117 and six CU-J Markdown trailing-whitespace findings. Main now combines the test context managers and preserves Markdown hard breaks using explicit escapes rather than trailing spaces. Correction commits: 0ce8f0c2, 32ca5cc8, ce39d3d0, 82c7bb62, 124161d6. Rerun of focused Ruff/unittest/compileall and root diff-check is pending; no post-correction PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-09 — VG-02.5 immutable stage-plan boundary hardening (LOCAL VALIDATION PENDING)

VideoStagePlan now enforces typed stage/backend identity, bounded reason codes, strict non-negative memory/thread values and backend/thread consistency at construction. Focused planner regressions were added. This protects the scheduler-to-adapter contract but does not implement independent stage processes or enable Metal/ANE. Source is committed on main; local Ruff/unittest/compileall/diff-check are pending. See the Video Generation Runtime and Chat Contract, Changelog and Validation Log.

---

## 2026-12-09 — CU-J Computer Use Visual Grounding and Input Orchestration (ARCHITECTURE REGISTERED)

ADR-139 and the normative CU-J amendment to `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` register the next additive Computer Use expansion. The source comparison confirmed existing AX observation, ScreenCaptureKit one-shot capture, VisualEvidenceStore, evidence projection, target resolution, Operation approval/execution and native input foundations. The current production Provider proposal and Action catalogue remain restricted to launch/focus; candidate interaction descriptors are not production authorization. No logical multi-pointer scheduler or general native input action surface was found.

**Task plan:** `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` — CU-J.0 through CU-J.8.

**Status:** documentation/architecture registration committed; source implementation, local validation and live macOS/Provider acceptance are not started by this registration. No test PASS is claimed.

---
## 2026-12-09 — VG-02.5 scheduler-integrated CPU stage placement (LOCAL VALIDATION PENDING)

The stage planner is now connected to the live video-generation scheduler and adapter. The scheduler creates the plan after queue admission and thermal admission, using a second fresh host-memory sample immediately before planning; the adapter translates it into explicit stable-diffusion.cpp module assignments for `te`, `diffusion` and `vae`, with model parameter residency expressed separately. The current Runtime is CPU-targeted, so the generated assignments are CPU-only. Unknown CPU stage working-set estimates are accepted only under the scheduler's existing host-memory guard; accelerator plans require explicit qualification and a measured estimate. The install/startup probe now requires `--backend` and `--params-backend`. This is module-level placement in one serial CLI process, not independent stage scheduling. Metal remains unqualified, ANE unimplemented, and upscale unavailable. Local Ruff/unittest/compileall/diff-check are pending; no PASS is claimed. See the roadmap, protocol, ADR-143/144 and Validation Log.

---
## 2026-12-09 — VG-02.5 CPU thread-budget source checkpoint (LOCAL VALIDATION PENDING)

A configurable soft CPU thread budget is now wired through the Backend scheduler and managed stable-diffusion.cpp adapter. `MYAGENT_VIDEO_RESERVED_CPU_CORES` defaults to `1`; physical-core count is obtained from the bounded macOS `sysctl` probe and the CLI receives `--threads max(1, physical_cores - reserved_cores)`. The install/startup probe requires the CLI's `--threads` option. This is not hard CPU affinity. CPU module-level stage placement is now wired through the typed planner; independent stage execution and GPU/Metal placement remain open because the managed Runtime is still CPU-targeted. Local validation of the latest integration is pending. See the VG-02.5 protocol, ADR-124, roadmap and Validation Log.

## 2026-12-09 — VG-02.5 in-flight memory guard source update (LOCAL VALIDATION PENDING)

The Backend video scheduler now rechecks host-wide available RAM every five seconds during generation and cancels only after two consecutive valid samples fall below the selected profile reserve. Recovery resets the pressure counter; unavailable/invalid in-flight samples are logged and do not independently cancel. The capability response publishes the guard interval and sample threshold. Focused regression tests cover sustained-pressure cancellation, transient-pressure recovery, cleanup, scheduler-slot release and published policy. Local Ruff/unittest/compileall rerun is pending. Soft CPU-thread reservation and CPU module-level placement are implemented in source; independent stage execution and GPU/Metal placement remain open because no qualified accelerator Runtime and measured stage working sets exist. See the VG-02.5 roadmap, video protocol and Validation Log.

## 2026-12-09 — VG-02.5 validation checkpoint

Backend focused validation: Ruff PASS, 62/62 unittests PASS, compileall clean. Desktop preflight widget tests: 6/6 PASS. Targeted Flutter analyze: 97 info-level diagnostics, no warning/error diagnostics shown; not a clean analyzer result. Diff-check clean. Dart format and macOS Debug/runtime acceptance remain pending; VG-02.5 is still partial. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — VG-02.5 validation corrections

The first local run on 15eb730cf exposed two Ruff findings and two thermal fixture failures (62 tests total). Fixes are committed on main (a82e748c, fb99a2a8, 14a4dc0a, 83b95ac7). Rerun is pending; VG-02.5 is not accepted. See docs/history/VALIDATION_LOG.md.

## 2026-12-09 — VG-02.5 partial source implementation checkpoint (LOCAL VALIDATION PENDING; PLACEMENT OPEN)

VG-02.5 now has a source implementation on main: request-scoped Balanced/Performance/Quiet profiles; a single-process Backend scheduler with bounded queue, duplicate-request rejection, memory headroom checks, queue/generation deadlines and cancellation cleanup; a bounded macOS thermal-throttle probe with sustained-signal recheck; Quiet child-process priority reduction; and Chat preflight/API propagation. Current execution remains one CPU-only stable-diffusion.cpp process at a time. No Metal/ANE or parallel GPU scheduling is claimed. A bounded in-flight host-wide memory guard is implemented; soft CPU-thread reservation and CPU module-level placement are implemented in source, while independent stage scheduling, accelerator placement and hardware benchmarks remain open. Developer-local Backend/Flutter validation remains pending. Details: docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md, docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md, ADR-124, ADR-145 and docs/history/VALIDATION_LOG.md.

## 2026-12-09 — VG-02.4 focused validation accepted

Developer-reported validation on 7f67dad7ecba5f2018f56dbecbeec033cd50cd7 passed targeted Ruff, 44 focused Backend unittests, compileall and repository-root diff-check. The non-failing one-second Wan deadline diagnostic does not establish real model inference. Metal/ANE activation and full VG-02 end-to-end acceptance remain open.

---

## 2026-12-09 — VG-02.4 Metal/GPU and Apple Neural Engine qualification (PARTIAL; METAL/ANE ACTIVATION BLOCKED; LOCAL VALIDATION PENDING)

The VG-02.4 capability-contract source slice reports host Metal support independently from the registered Runtime target and actual execution eligibility; this is not accelerator activation. The current stable-diffusion.cpp Runtime remains CPU-only; Metal is not activated without a trusted Metal-enabled package/build identity and real Wan Metal inference evidence. ANE is explicitly not implemented for video because no model-specific Core ML video adapter or approved converted artifact exists. Typed API fields and fail-closed regression tests are committed; local validation is pending. Full VG-02 E2E remains deferred until all VG-02 work packages are implemented. Source commits: API `220a2c95da4288a651dd3f7db26f04191bb8da91`, `a32e2b2e7993672773c1b26978320c472181df2d`, `8f300764b1d141d8c32975d347a5146b4a216a2e`; tests `15266d284a068840fc221f5fccca2e9ae8086d05`, `d0f479d69adcfef97fbfa06905f2180731ea34f6`, `2a89484126fd475ebd4233ccd5764d6e96b11075`. See the VG-02.4 roadmap, video protocol, ADR-124 and Validation Log.

---

## 2026-12-09 — VG-02.3 focused validation PASS

Developer-local validation on `c0bb7076f5567ca0553b688799ecdce4c53baf75` passed: targeted Ruff, **41 focused Backend unittests**, targeted compileall and repository-root diff-check. The suite printed a non-failing `Wan video generation exceeded its 1s deadline` diagnostic but completed `OK`; this does not establish real inference. VG-02.3 focused validation is PASS; full VG-02 E2E and real Wan/device qualification remain deferred until all VG-02 work packages are implemented. See the VG-02.3 roadmap entry and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-09 — VG-02.3 validation-driven correction (LOCAL RERUN PENDING)

Developer validation identified a Ruff BLE001 issue in cancellation cleanup, two non-finite CFG tests that were rejected by the HTTP client's JSON encoder before reaching the API, and contract EOF whitespace. Cancellation now reaps the request-owned task via `asyncio.gather(return_exceptions=True)`; NaN/Infinity are tested directly at the Pydantic boundary; contract EOF whitespace is normalized. Corrective source commits: `904afe4d908f258cc5247847e61eb5800130842b`, `fdee63c4c1f754f5f602330102c60c9fd60ba16e`, `836543512342ec06c62c1ce9641b0f2e77a59c48`. Post-fix local validation is pending; VG-02.3 is not yet marked PASS.

---
## 2026-12-09 — VG-02.3 Backend typed contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Video generation requests now enforce strict server-side numeric/type/length bounds, and capability plus generation responses use typed schemas for the effective profile and transient AVI metadata. Capability output reports managed CPU Runtime state as active, inactive or unavailable, separately from the supported target; actual device selection remains unverified and Metal/ANE remain unqualified. Cancellation awaits cleanup of the owned generation task. API regression tests cover invalid numeric/type boundaries, schema-v1 defaults, Runtime state, typed successful response metadata and cancellation cleanup. Local validation is pending; E2E/real Wan validation remains deferred until all VG-02 work packages are implemented. See the VG-02.3 roadmap record, video contract and Validation Log.

---
## 2026-12-09 — VG-02.2 AVI output metadata verification (LOCAL VALIDATION PENDING)

The Wan adapter now parses bounded RIFF/AVI headers, verifies exactly one video stream, checks dimensions/rate/frame counts against the requested profile, counts video frame chunks in `movi`, derives returned duration from stream timing metadata, and enforces duration/frame/FPS plus profile/asset consistency at the asset boundary. Regression fixtures cover consistent and inconsistent AVI containers. Developer-local focused unittests passed (35 tests), compileall and diff-check completed cleanly. Ruff found UP035, fixed on main in `4d0e568457ef03c913c44af6d1cfcdf9951da0af`; rerun is pending. Real managed-CLI/macOS Debug output inspection remains pending; no PASS is claimed. See docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-09 — VG-02.2 resolution dropdown layout follow-up (LOCAL REVALIDATION PENDING)

Developer-local validation reported Backend Ruff, 30 focused Python tests and compileall passing, but five Flutter widget tests failed on a 25 px horizontal overflow in the resolution preset dropdown. Main now sets that dropdown to expand within the available width and asserts no captured layout exception during test mounting. Source/test commits: d6b65d0c4feb853d153758d109e0a3848e822079, 5ddac99a6fd296b925095767a995af2d1a49ca28. Post-fix Flutter test and analyzer reruns remain pending; VG-02.2 is not accepted. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-09 — VG-02.2 video quality profile implementation

VG-02.2 source is implemented directly on main: Chat preflight profile controls; schema-v1 request; exact frame-count duration validation; deterministic resolution/aspect/native alignment; per-aspect capability endpoint consumed by Desktop preflight; native-only fail-closed post-processing; and profile metadata retained with the transient AVI asset. 144p downscale and 2K/4K upscale are not available. Local Backend/Flutter validation and macOS Debug acceptance are pending; no PASS is claimed. Formatting was intentionally omitted per maintainer instruction. See the roadmap and Validation Log.

---

## 2026-12-09 — VG-02.1 Chat video-generation preflight (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The selected local Video Provider Chat flow now shows a confirmation dialog with the selected model and original prompt before starting generation. Cancel/dismiss creates no video request or transcript turn; confirmation continues the existing T2V lifecycle. This is VG-02.1 only; quality settings and hardware optimization remain open. Local Flutter validation and macOS Debug verification are pending. See docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md and docs/history/VALIDATION_LOG.md. Source/test commits: 5e56b48fc9224efc3e4fd91c8ca13ad967af4c5c, eeafc8d134d48764480d72e2eeae479e2a0d2ab5, 04711c1f53c2b06b44121a42b588a08647222556, 0a55b4ff3cb347f3f085de8119b5ee6bd9ada355, a20953a89e7824d944bb42d0276f907c269c3192; docs commits: b61f43955b4e32ea473e2b50eecc953a9093dc7f, 90d4fdba49ab271d8756ef52f38bfdfac23afea3, 85ac3f6725e08c933282e6216e12b9b0d554ecb6, 6aecad56f4369da03618213f419d8a873213192c, 22af20490138825e7664feb3f6127e9e86408662.

---

## 2026-12-08 — VG-02 video quality controls and Apple Silicon optimization batch registered

A new bounded roadmap batch covers the Chat pre-generation video settings panel, resolution/duration/detail contracts, native-versus-upscaled output, Apple Silicon compute qualification, resource-aware CPU/GPU scheduling, thermal safeguards and a separately gated ANE feasibility study. Registration only; implementation and local/hardware validation remain pending. See docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md (VG-02). Documentation commits: roadmap 9644c9a9c0e11b0226700c0cf9f09ea8fb2f0255, project context 9e96ebe1b0c5a7c26247598859134644f931686f, changelog 4671bd913431bb645ea2211a7790ba05fb40879d.

---

## 2026-12-08 — Computer Use installed-application catalog (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now schedules a local-only installed macOS application catalog refresh after Backend readiness on every launch. The Backend reads bounded bundle metadata from standard application roots, indexes exact display names/bundle names/bundle IDs in memory, and shares that resolver with Semantic Layer and macOS launch. Ambiguous names fail closed. The Settings Running Applications Diagnostic entry is removed; startup discovery does not use Accessibility, read window titles/documents, access the network, persist the catalog, or disclose inventory to Providers. Local Backend/Flutter validation and live macOS Computer Use verification remain pending. See ADR-142, docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-08 — Backend startup Ruff follow-up

The developer's second local validation run reported 82 focused unittests passing and compileall completing without diagnostics, with one remaining Ruff I001 import-order finding in `backend/main.py`. The `api.task` imports were split in commit `136dfb71cd70f6c36c65bfa17b14156dd65fc555`. Ruff and tests require a post-fix rerun; no post-fix PASS is claimed. Details are in `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — stable-diffusion.cpp startup reconciliation local validation follow-up

The developer's first local Backend run reported 2 Ruff findings in `main.py`, 1 path-normalization test failure out of 82 unittests, and a clean `compileall -q` completion. Main now contains the import/exception cleanup and a macOS canonical-path test correction. Focused post-fix Ruff, unittest and compileall reruns are pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — stable-diffusion.cpp existing-install startup reconciliation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend lifespan now reconciles one already-registered official stable-diffusion.cpp macOS arm64 installation after installer-owned crash recovery. It validates the exact Registry source/release metadata and managed package path, re-runs the bounded shell-free Wan CLI capability probe, and activates the existing record without downloading or reinstalling. Invalid/missing executables and failed probes remain inactive; multiple installed versions are not guessed. Other Runtime IDs and targets are unchanged. Regression tests cover success, fail-closed probe behavior, startup worker-thread execution and recovery-failure blocking. Local Backend Ruff/unittest/compileall and real macOS startup/card smoke remain pending. See ADR-141, the Runtime Package Installation Contract, CHANGELOG and VALIDATION_LOG.

## 2026-12-08 — stable-diffusion.cpp automatic activation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The official macOS arm64 stable-diffusion.cpp install path now performs a bounded, shell-free `sd-cli --help` health/capability probe against the staged executable, verifies the Wan CLI option surface used by the video adapter, and atomically registers plus activates the exact release. Failed probes do not publish a Runtime record or switch active state. The Desktop Managed Runtime Activation panel and manual controls are removed; Bundled inference engine cards derive Active state from the Registry record. The generic Backend activation API/controller remains for other existing lifecycle consumers.

This is a CLI health/option-surface check, not a Wan model-load or real video-generation test. GitHub publisher authentication is still unverified when no publisher digest is supplied. Backend/Flutter local validation, macOS Debug launch, actual installation and Wan generation remain pending. See ADR-141, docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Native Inference Discovery grid focused validation (TEST PASS; MACOS UI PENDING)

Developer-reported local Flutter test: `flutter test test/models/model_catalog_grid_layout_test.dart` — **5 tests passed**. Targeted analyzer completed with 9 info-level `curly_braces_in_flow_control_structures` findings and no warning-/error-level diagnostics in the supplied output; this is not analyzer-clean. Dart formatting and macOS Debug visual verification remain pending. The original 80 px runtime overflow has not yet been confirmed resolved in the app. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — Native Inference Discovery grid height correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The Discovery Models result viewport now derives its height from the number of cards actually rendered, the responsive column count, and the same 326 px card extent / 20 px row spacing used by the GridView. The prior fixed calculation assumed eight cards at 286 px each, while the actual cards were 326 px; at four columns this under-sized the viewport by exactly 80 px. Shared layout constants and regression tests cover the reported eight-card case, additional rows, the 20-card page limit, empty state and invalid geometry. The outer page remains the vertical scroll owner; no nested scrolling or card clipping was introduced.

Source changes: `desktop/lib/models/model_catalog_grid_layout.dart`, `desktop/lib/screens/native_inference_screen.dart`; regression: `desktop/test/models/model_catalog_grid_layout_test.dart`.

Local Dart formatting, Flutter test, analyzer and macOS Debug UI verification are pending. No PASS is claimed until run locally.

## 2026-12-08 — Runtime Activation visibility and fail-closed eligibility (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed Runtime Activation is now always visible in System & Inference Engines. Installed Runtime inventory is shown independently from activation status; Activate is enabled only for an exact identity reported by the trusted Backend activation profile. Missing controller/startup recovery and unsupported runtime profiles are displayed as disabled states. stable-diffusion.cpp remains outside the currently supported activation profile and requires a trusted exact-artifact candidate/probe policy before it can be activated. No activation or inference readiness is claimed. Widget regression tests are added; local Flutter validation remains pending. See docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md.

## 2026-12-08 — Chat video Computer Use guard syntax correction (LOCAL REVALIDATION PENDING)

A developer-local Flutter test/analyzer run exposed a missing closing delimiter in the Computer Use guard for selected Video Generation models. The `SnackBar` invocation is now closed before the early return. Source commit: `b81083fdaa72c210472ede8954501e62d978ea6e`. The supplied run failed on the pre-fix revision; rerunning the focused Flutter tests and analyzer on the corrected `main` revision remains pending. See docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Chat Video Generation uses Add Model (LOCAL VALIDATION PENDING)

Video Generation is now integrated into the standard Chat → Add Model specialty picker rather than a dedicated Composer toggle. The picker reads the dedicated local Video Provider inventory, displays enabled models, and enables selection only when Wan 2.2 components and the compatible managed Runtime are ready. The selected model appears as a Chat chip and routes prompt submission through the typed video-generation path. The Composer toggle/dropdown are removed; image and video generation selections are mutually exclusive and conversation-scoped. Source commits: `ecf2b6ac`, `d79f7738`, `a58fdaf2`, `8f0b5a7d`, `88ae0e51`, `e66a4bda`, `844a33a6`, `2dd30a30`, `a9aa4897`, `2de2bd25`, `d9c325d8`, `173a173b`, `77a24fc0`, `4b6bd7b5`, `0a75e694`, `9c5f12e7`, `db8b327a`, `6d4e650e`. Local Flutter/macOS validation and real Wan generation remain pending. See docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Chat video save/open compile correction (LOCAL VALIDATION PENDING)

The Desktop video result card now passes the `Uri` returned by `FilePicker.saveFile` directly to `launchUrl`, correcting the reported macOS Debug compile-time type mismatch. Source commit: `0667661dec45070cf4baff7b73148e8c6315d13b`. The corrected source still requires developer-local macOS Debug build validation; no PASS is claimed. See docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Chat Video Generation source slice

VG-01 has a source implementation for Wan 2.2 TI2V text-to-video from Chat: exact local Video Provider selection, active managed stable-diffusion.cpp Runtime dispatch, request/conversation-owned transient AVI assets, authenticated Desktop retrieval and a transcript-bound result card. The result card saves the AVI and opens it in the default OS player. The initial explicit Composer Video mode was superseded on 2026-12-08 by the standard Chat → Add Model → Video generation specialty and selected-model chip.

This slice is SOURCE IMPLEMENTED — LOCAL VALIDATION PENDING, not accepted. No model-backed generation or local tests have been run in this source-edit environment. Image-to-video, embedded playback and durable video asset lifecycle remain open. See docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md, docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md and docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Wan 2.2 dependency resolution source correction

The Get Dependencies failure was traced to an incorrect VAE source mapping: the resolver requested a Comfy-Org split-files path, while the published `off-grid-ai/Wan2.2-TI2V-5B-GGUF` repository stores `wan2.2_vae.safetensors` at its root. The resolver now reads that file's revision, size and publisher SHA-256 from the exact downloaded model revision; UMT5 remains pinned to the companion repository. The generic component-plan fallback is aligned. Focused regression tests were added. Local validation and a live Desktop retry are pending; see docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Downloaded-model dependency resolution diagnostics

Backend now returns bounded, safe reason codes for dependency metadata and manifest failures instead of collapsing all failures into an opaque message. Architecture-rule component lookup shares the canonical pinned Hub metadata/digest parser. Invalid model identity is separated from upstream resolution failure, and a valid empty dependency plan remains a no-dependency state. Regression tests were added; local validation is pending in docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Desktop native inference screen source repair (LOCAL VALIDATION PENDING)

The truncated downloaded-model dependency-info method and detached completion-action method body in desktop/lib/screens/native_inference_screen.dart were repaired on main. The orphaned duplicate fragment after the artwork painter was removed; downloaded-model dependency discovery and Hugging Face package completion behavior are preserved. Source commit: 115bee0c4f09dbb514f3523f22d51eb47bf4032e.

Local Dart formatter, analyzer, Flutter tests, and macOS debug build remain pending. No validation PASS is claimed. See docs/history/VALIDATION_LOG.md.

## 2026-12-08 — Dependency acquisition implementation record

Downloaded-model dependency resolution is implemented on `main` (implementation commit `3b68fc5a8fa892ef9339303766bf34006baf651d`). Local validation is pending in `docs/history/VALIDATION_LOG.md`.



## 2026-12-08 — CU-GGUF.2 request-contract correction (LOCAL VALIDATION PENDING)

The Desktop-reported `422 INVALID_GGUF_COMPUTER_USE_REQUEST` was caused by a wire-contract mismatch: the shared OpenAI-compatible Provider transport includes `stream: false`, but the dedicated GGUF Computer Use endpoint rejected that field as unexpected. The endpoint now accepts exactly boolean false and still rejects streaming. API regression coverage was added. Source is committed to main; local Backend validation and live Debug Desktop retest are pending. No Computer Use runtime success is claimed. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-08 — Downloaded-model dependency acquisition

See `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md` for the dependency resolution and download contract. Implementation is committed on main; local validation remains pending in `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — CI status for model package completion

Backend CI retry ended before runner allocation (runner_id 0, no steps/logs); Desktop CI was cancelled before steps. No CI tests ran to a reportable result. Local Backend/Flutter validation is pending.

## 2026-12-08 — Final Hugging Face package completion corrections

The final Local AI Setup source patch on main includes bounded Desktop completion actions, retained verified files during package extension, pinned authenticated metadata for gated repositories, and distinct authentication/access-denied error handling. The Desktop screen was restored from its exact pre-change blob before reapplying the feature patch. Final source commits: 180d6e9d19584470b80253c1c347e6252c94c766, 7d69563d4ac4a9ccf96a9bca4858283f1f47a964, e64e1fea413863ce955aa819c6221a0536d813d6, 43be53db0b4d1740c6c948c9d5692621ede0e562. Local Backend/Flutter validation remains pending.
## 2026-12-08 — Complete Hugging Face model package downloads

Source implementation and regression tests committed to main in fe9a1b4d03bac2957613d7dbf7d0edd3368fe073 and 31b6b7afd9dd27365a2456610b53abe5993c13ae. Discovery model-package downloads now require the complete pinned repository file inventory; legacy Hugging Face downloaded packages expose **Complete Download**, extend verified subset manifests, retain verified files, and publish package_complete: true only after successful package completion. Whisper remains a deliberate single-artifact selection. Local Backend/Flutter validation is pending; no PASS is recorded.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, and publishes an inactive managed Runtime record. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or establish model compatibility, activation, readiness, or a working video inference adapter. Those remain separate roadmap work.

Source implementation commits: 71dcb49d, ca3c188e, 5f30d40f, 4f21e419, c5dab1d5, 03808fe1, 3a027941, 85ad1435, aa2177bf, f0f6813b, 1ffcd18d, 484535d8, 556e0d83, 6d706934, 60df4bc1, b813655b.
Regression commits: b47c4858, 5180a01c, 08be286a, 914dca85, 64d05654, 91da4e71, 392cff8d, c297e6c1, a5a70894, 98b3bb26, 270910e1, 5a4577bf.
Documentation/validation commits: 9618b318, a2749f7f, c285a47c, 0118afe5, b71c09e2, 55c1429e, be84b94a, 5a08f6a9, c79db43d, 90eccd48, 10c6fa60, dc6361d4, a0bb30dc. Local validation remains pending.
Additional CPU-target/Registry/UI commits: 4f21e419, aa2177bf, 3a027941, 3424edcc, 0c903ecf, 556e0d83, 6d706934, 5a4577bf, 3ed9fe8c, 64c22f5c, 4663d36e, fb214a6e, d89f27fd, 1085d71f.
Additional documentation commits: dc6361d4, a0bb30dc, 8a059866, eb4692cf, 583cf466, d41dcd55, 36fbbbe6, d2f00f85, 1c7ea66b, 9cc5f94a, 6711db4a. Local validation remains pending.
CPU target, release build evidence and final UI/docs commits: 3424edcc, 3ed9fe8c, 64c22f5c, 4663d36e, fb214a6e, d89f27fd, 1085d71f, 8b53248d, dc6361d4, a0bb30dc, eb4692cf, 583cf466, d41dcd55, 36fbbbe6, d2f00f85, 1c7ea66b, 9cc5f94a, 6711db4a, 0a807018, bdf2df37, 7a706a38, 6e85dace, bba61c9a, d181f73a. Local validation remains pending.
Final Registry, release-layout, CPU-conservative target and Metal-qualification commits: 3424edcc, 3ed9fe8c, 64c22f5c, 4663d36e, fb214a6e, 00758f52, 47c91a6a, 3a6ad8bf, e58a0d17, 7136f920, 0b46c395, 87bced37, 6210668c, c4cad682, 8b53248d, 36378779, adfe0b58, df5e9db5, 52856be9, b6935c0b, 5e6f1f0a. Local validation remains pending.
Final lifecycle/roadmap corrections: 4a336891, 6ea57ac6, 897bab6b, df915b01, 8e412bc2. Source/docs head before the final follow-up wording corrections: 8e412bc266f1b1bf24714facd8cb649f0b6376b5. Local validation remains pending.
Final source-evidence and wording corrections: e7ad0a2f, fa40f324, fe4c11c1. Local Backend/Flutter tests and target-host smoke remain pending.
Final test-fixture and model-lifecycle documentation commits: b1cb9eb5, 366ee406, c9b7e7f8. These are source/test/docs changes only; no local validation PASS is recorded.

## 2026-12-07 — Diffusers Direct PyPI moved to local Backend execution

The primary macOS Direct Upstream PyPI Diffusers install path now invokes RuntimeManifestV2Installer.install_diffusers_wheelhouse() directly. The XPC Worker, Runner relay, App Group transfer and Worker sandbox/network capability probe are removed from this source path. Backend uses its own sys.executable to create the managed venv and install the exact previously downloaded and SHA-256-verified wheelhouse; pip check, exact versions, Diffusers/CogVideoX imports and MPS checks remain. One-time consent, re-resolution, cancellation, process timeouts, private staging and atomic inactive Registry publication remain. The accepted trade-off is that package installation no longer runs under the XPC Worker sandbox/network-denial boundary. The separate offline ZIP-bundle path is unchanged. Source/test commits: 70a1441c, a2259795, 454fc4d0, c100a2b2, daf67e4c, 4092a593, bb8337ae, 02b54e1e, a3c9efff, b6e8f3dc, 4b4c4018, 80f18b0d, 873d8d5f. Local validation and a live macOS install are pending; no success is claimed.

## 2026-12-07 — Worker signing metadata API compile correction

Developer-reported Debug build exposed a Swift API type mismatch in the initial Team ID metadata fix: `SecCodeCopySelf` returns `SecCode`, but `SecCodeCopySigningInformation` requires `SecStaticCode`. Corrected Worker implementation to create a static code object from its own executable URL using `SecStaticCodeCreateWithPath`. Commit: `3291bf388e9f768480c46c7b1c6c89abdb2be59c`. Rebuild, RunnerTests and live Diffusers retry remain pending.

## 2026-12-07 — Worker Team ID source correction

A live Diffusers 0.43.0 attempt reached Worker execution and failed with `worker_service_parent_invalid`. Source inspection found that the Worker read its Team ID through `SecTaskCopyValueForEntitlement("com.apple.developer.team-identifier")`; this identity should be derived from the running executable's code-signing metadata. The Worker now uses `SecCodeCopySelf` + `SecCodeCopySigningInformation` and validates the returned Team ID before applying the unchanged strict Service-parent signature requirement. Added protocol-level extraction tests. Commits: `993f9c46aa729376dd7186be033be9e883a7ef48`, `40ef026389ff80db972068a9c0ce5f6ee06e0f69`, `49e50959c24f2acb7a009df9ec742d18fefcf98d`. Local macOS build/RunnerTests and live Diffusers retry are pending; no successful install is claimed.

## 2026-12-07 — Worker request stdin EOF regression

Diffusers 0.43.0 live installation progressed to `create_environment` but failed with `worker_execution_request_invalid`. Source review identified a Worker stdin bug: EOF from `FileHandle.read(upToCount:)` was handled as a read error, causing already-read request bytes to be discarded. A bounded collector now treats nil/empty as EOF, returns accumulated bytes for protocol decoding, and rejects empty, oversized, or errored input. Added regression tests for multi-chunk EOF, empty input and oversized input. Source/test commits: `953cc35d70080e7038f5fced7e7a7987ff60b8d8`, `60164db240bee1c4fc4f6201d663186337c40e19`, `df2b2098c2bb77a371367a45ceea771595302e11`. Latest macOS validation and live install retry are pending; no install success is claimed.

## 2026-12-07 — Diffusers Worker process exit diagnostics

The developer reported a complete macOS `RunnerTests` run ending in `TEST SUCCEEDED`; all displayed tests passed, including request-bound Worker execution response and preflight regression tests. This validates the tested revision only. A live Diffusers 0.43.0 retry still failed at `create_environment` with `worker_process_nonzero_exit`.

The Service now maps fixed Worker process exit status 64 to `worker_execution_request_invalid` and status 78 to `worker_entitlement_probe_unavailable`; other non-zero statuses retain the generic safe code. This preserves only bounded categories and does not expose stderr or weaken security gates. Source: `49c20aac3cad7f3dceddc60d3aa445aa17cb982c`, `d926c30e112995a1c92b339a74d5df1a8b94107f`; regression test: `8c31c00b68e82ef3496a8dd63f76e51430493613`. Latest local RunnerTests/build and live install retry are pending. Installation is not confirmed.

## 2026-12-07 — Diffusers create_environment Worker preflight diagnostics

The developer's latest live Diffusers 0.43.0 install failed at `create_environment` with `OFFLINE_RUNTIME_XPC_WORKER_CREATE_ENVIRONMENT_WORKER_PROCESS_NONZERO_EXIT`. The error proves the embedded Worker process exited nonzero during `create_environment`, but does not identify the exit path. Source inspection found that the Worker’s combined preflight guard can also return no response for sandbox, inherited-sandbox, network-entitlement or trusted Service-parent rejection, causing an opaque exit 64; malformed input follows the same fail-closed path. The Worker now emits request-bound fixed categories for those security preflight rejections while malformed/unreadable requests remain fail-closed. Source commits: `47e70924dea30273c949239919ae93a2b556796e`, `89debab9a6e7e8acbe7ba606144975714340f6f5`, `9233da5067f2acc4650bdcb20d7b91497f1a9a15`, `55e391350a48e3801c9dd2e8ad21d40279c60487`. macOS RunnerTests and live retry are pending; no successful installation is claimed.

## 2026-12-07 — macOS RunnerTests passed for XPC Worker diagnostics

Developer reported that the macOS `RunnerTests` suite passed with `TEST SUCCEEDED`, including the request-bound Worker execution failure-response test. The result validates the Runner test target only; a rebuilt app and live Diffusers 0.43.0 installation have not yet been verified. Next step is to retry installation with the newly built app and inspect the structured failure code if needed.

## 2026-12-07 — XPC Worker execution diagnostics improved

A developer-reported Diffusers install returned `OFFLINE_RUNTIME_XPC_WORKER_EXECUTE_INVALID_RESPONSE`. Source inspection established that this wrapper means the XPC execution reply was nil or failed request-bound response validation; the Service previously collapsed several distinct Worker failures into nil. The Service now emits bounded protocol-v1 failure responses for valid command requests, preserving safe categories such as Worker readiness, signature, process launch/input, timeout, exit, response validation and workspace lifecycle. RunnerTests cover request-bound failed-response decoding. Commits: `fcb6c392e578572f60d45c51909aaa162b104313`, `8eb59aad41c6bb6859558a06fb7a4fd0029b91b7`. Local macOS build/XCTest and a live Diffusers retry remain pending; no successful install is claimed.

## 2026-12-07 — XPC transport test fixture correction

Developer-local validation exposed one failing regression: the new `test_execute_command_preserves_safe_xpc_transport_diagnostic` fixture contained a literal backslash-plus-`n` rather than a newline, so the allowlist parser correctly did not recognize the diagnostic line. Corrected the fixture to provide an actual newline in source commit `ef0ec2a79d05841c993b91a60f4ab4351d9e1da1`. The user's run also reported Ruff PASS and compileall PASS; unittest must be rerun to confirm the fixture correction. No runtime behavior change was required.

## 2026-12-07 — Diffusers execute-command XPC failure categories (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Follow-up to the Backend stderr-preservation fix: the signed OfflineRuntimeClient now emits the XPC client's fixed execute-command failure category (`xpc_execute_connection_interrupted`, `xpc_execute_connection_invalidated`, `xpc_execute_connection_timed_out`, `xpc_execute_invalid_response`, etc.) instead of collapsing all execute-command XPC errors into `xpc_stage_transfer_failed`. Backend maps only the exact bounded `xpc_execute_[a-z0-9_]{1,80}` token to `offline_runtime_xpc_worker_execute_<reason>`; arbitrary stderr remains suppressed. Added a classifier regression. Source commits: `f60cbad26efa9de35f333eac134b124c2b309a9b`, `2571cfb7a4e2fe3f9cea3d46491886736e1a0442`, `8dcfddd09cad71de5450b6a82aa19bde9799ad8b`. Local Backend tests/Ruff/compileall and macOS Runner/Service build/XCTest are pending. No live XPC or install PASS is claimed.

## 2026-12-07 — Diffusers XPC command transport diagnostic preservation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend XPC command adapter now retains the Helper's bounded stderr and, when a fixed Worker command exits nonzero without a valid JSON response, surfaces only a recognized safe diagnostic token. `xpc_stage_transfer_failed` is mapped to `offline_runtime_xpc_worker_stage_transfer_failed`; unrecognized stderr (including paths/free-form text) remains hidden and the generic `offline_runtime_xpc_worker_command_transport_failed` is retained. Added regressions for both allowlisted mapping and sensitive-text rejection. This is diagnostic-only: no Worker execution, wheel, sandbox, network, signature, consent or install policy changed. Source/test commits: `4cb45c7e7228667e82c170583f09c6eed08e15e3`, `6db7d10fd10fe303f56f6cc28cb9a58984fa3ca5`. Local unittest/Ruff/compileall and a repeat live Debug install are pending; no install success is claimed.

## 2026-12-07 — Diffusers Worker command failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend XPC stage adapter now preserves the validated Managed Worker response's fixed `error_code` and adds the exact command stage to a failed result (for example, `offline_runtime_xpc_worker_install_wheels_worker_command_failed` or `offline_runtime_xpc_worker_create_environment_worker_command_timed_out`). Previously every failed/cancelled Worker response was collapsed to `offline_runtime_xpc_worker_command_failed`, obscuring whether environment creation, wheel installation or validation failed. Added Backend regressions for install-command failure and environment-creation timeout. No Worker command, wheel policy, sandbox, network entitlement, signature or execution gate changed. Local unittest/Ruff/compileall and a repeat live Install remain pending; no install success is claimed.

## 2026-12-07 — Offline Runtime Runner relay reports the real helper failure cause (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- First live Diffusers Install (Debug) downloaded all wheels, then failed in `installing` with `OFFLINE_RUNTIME_XPC_HELPER_STREAM_INVALID`. The Swift Runner relay collapsed four different rejections (stdout over limit, stderr over limit, stdout write failure, stdin forwarding failure) into that single code and dropped the Helper's own stderr reason.
- The relay now emits distinct fixed codes: `helper_stdout_limit`, `helper_stderr_limit`, `helper_stdout_write_failed`, `helper_rejected_<helper reason token>` (when the Helper died early and its first stderr line is a bounded `[a-z0-9_]` token such as `source_wheel_invalid`), `helper_input_<kind>_exit_<status>`, with `helper_stream_invalid` kept as the fallback. The Backend already forwards any `offline_runtime_runner_[a-z0-9_]{1,80}` line as `offline_runtime_xpc_<suffix>`, so no Backend change is needed.
- Added `RunnerTests` coverage for the token parser and the cause mapping. No limit, sandbox, signature or execution-gate behaviour changed; this is diagnostics only and does not by itself fix the install.
- Swift build/XCTest and a repeat live Install are **PENDING**.

## 2026-12-07 — Diffusers engine-card Install routed to the direct PyPI review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine card's Install button no longer opens a ZIP file picker. It now calls the existing standalone Runtime review (`POST /runtime-consent/review?runtime_id=diffusers`), mirroring the llama.cpp standalone flow, and shows the exact official-PyPI wheelhouse candidate. The candidate's own "Install Diffusers" button remains the one-time consent; approval, XPC Worker execution and Installer publication reuse the unchanged Backend path. The offline-bundle ZIP review method is retained in the screen but is no longer bound to the card.

Desktop-only change: `native_inference_screen.dart`, `bundled_inference_engines_section.dart` and the card routing widget test. No Backend, XPC or Swift gate was changed: `execution_enabled` and the Debug-only Worker gate remain exactly as before, so installation stays non-installable (with its explicit lock text) until the signed Worker readiness probe passes, and Release/Profile remain disabled. Local `flutter test`, `flutter analyze` and a live in-app Install run are pending; no PASS is claimed.

---

## 2026-12-06 — Diffusers review-card overflow correction (FOCUSED FLUTTER SUITE PASS)

The 456 px expanded Diffusers review card correction passed the developer's local macOS focused Flutter suite: **154 tests passed** across `native_inference_service_test.dart` and `bundled_inference_engines_section_test.dart`. The exact command and evidence scope are recorded in `docs/history/VALIDATION_LOG.md`. This confirms the focused Widget/service regressions only; Dart format, analyzer, packaged-app/XPC installation and actual Diffusers runtime acceptance remain open.

---

## 2026-12-06 — Provider HTTP diagnostics implemented (LOCAL VALIDATION PENDING)

Dynamic HTTP Provider failures now preserve only HTTP status and a bounded stable API error code; ProviderBridge surfaces these safe fields instead of the generic execution-failed message. Regression tests cover extraction, unsafe-code rejection and bridge propagation. No raw response body or sensitive request/transport data is exposed. Local pytest/Ruff/compileall and a Debug Desktop retest remain pending; the previous Computer Use HTTP 422 cause is still unknown.

---

## 2026-12-06 — ADR-137 bounded tokenizer extraction local validation PASS (DEVELOPER-REPORTED; TOKEN REVIEW PENDING)

The developer reports local macOS validation from `backend/`: 10 tests passed in `tests.test_gguf_metadata_parser`; targeted Ruff reported **All checks passed!**; targeted compileall exited without diagnostics. The bounded tokenizer CLI successfully wrote a 1,461-byte sample containing 16 initial vocabulary entries and 4 special-token entries from the selected Gemma 3 4B IT Q4_0 GGUF (vocabulary 262,144). The inert chat-template CLI extracted 1,322 UTF-8 bytes with SHA-256 `6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59`, matching the inventoried fingerprint; the template was not executed.

This closes only the parser regression/lint/compile and real-artifact extraction-tool execution gates. The generated JSON and template text still require manual review. Canonical tokenizer parity, source model provenance/license, converter feasibility, Core ML conversion/load/generation parity and ANE execution remain unproven. LGCF-ANE-T1 remains **PARTIAL / BLOCKED**. See the T1 compatibility matrix and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 targeted static checks PASS (DEVELOPER-REPORTED; APP RUNTIME GATE OPEN)

After fast-forwarding to main, the developer ran targeted Ruff over the GGUF Computer Use inference module, native inference API and the two GGUF Computer Use inference/live test modules: **All checks passed!** Targeted compileall for the inference module and native inference API also exited successfully without diagnostics. Together with the previously recorded real Gemma live test (**1 passed**) and six-module integration suite (**38 passed, 17 subtests passed**), the targeted CU-GGUF.2 developer-local checks are green.

The fast-forward also added separate GGUF metadata parser and Diffusers XPC files; the reported Ruff/compileall command did not cover those new files. The local llama-server candidate is not the signed /Applications/MyAgent.app runtime. Packaged runtime verification and broader release acceptance remain open; CU-GGUF.2 is not declared fully closed.

---

## 2026-12-06 — CU-GGUF.2 focused and real-model live pytest PASS (DEVELOPER-REPORTED; RELEASE GATES OPEN)

After synchronizing to main at 8d29c270a0ba4c8e66e152ae95eb30552271fbc6, the developer reran the updated live test against the existing Gemma 3 4B IT GGUF and local llama-server candidate: **1 passed in 19.62s**. The six-module focused integration selection then passed **38 tests and 17 subtests in 11.08s**. Both runs reported one non-failing AnyIO PytestRemovedIn10Warning from its deprecated CallSpec2 alias under CPython 3.14.

The live positive completion and deterministic unregistered-Tool rejection control passed. The focused suite covers GGUF API/inference/live, structured output, ingress provenance and route integration. This is developer-reported pytest evidence only: targeted Ruff/compileall reruns on the exact current checkout and signed /Applications/MyAgent.app runtime acceptance remain separate. CU-GGUF.2 is not declared fully closed. The inference engine, shared strict decoder, trusted Registry and Request-bound admission/execution gates remain unchanged.

---

## 2026-12-06 — ADR-137 embedded tokenizer inventory consistency check (METADATA-ONLY PASS)

A local Python inspection of the supplied base inventory JSON passed 10 structural checks: Gemma 3 architecture; equal 262,144 token/score/token-type counts; special-token IDs within vocabulary bounds; BOS enabled and EOS disabled; and explicit absence of canonical tokenizer JSON, merges and added-token inventory metadata. The embedded array fingerprints agree with the developer's enriched-inventory output. This does not execute tokenization or establish canonical parity; raw GGUF tokenization and source-tokenizer comparison remain BLOCKED. See the T1 compatibility matrix and validation log.

---

## 2026-12-06 — ADR-137 embedded Gemma tokenizer inventory continuation (PARITY BLOCKED)

Only the selected Gemma 3 4B IT GGUF is currently available; the original Google tokenizer.model, tokenizer.json and config.json are not. ADR-137, the T1 compatibility matrix and inference contract now record the embedded GGUF token/score/type arrays, their fingerprints, special-token IDs/flags and chat-template fingerprint. Structural/internal-consistency analysis may continue from this evidence. The GGUF tokenizer_model=llama label does not prove canonical Gemma tokenizer equivalence; token-ID, normalization/pre-tokenization, special-token and chat-template behavioral parity remain BLOCKED pending an independently authenticated canonical reference. No converter/Core ML/ANE acceptance is implied. This documentation-only update was not locally validated; see docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — GGUF focused validation and deterministic live rejection correction (RETEST PENDING)

Developer-reported focused pytest now passes **38 tests and 17 subtests**, with one non-failing AnyIO deprecation warning. The live Gemma positive completion generated `observe_application` for TextEdit and passed the production decoder and trusted Registry. The previous live test then failed because it expected unconstrained text completion to emit an arbitrary unregistered sentinel in response to a conflicting prompt; Gemma repeated the valid Tool instead. This is a test-design flaw, not evidence of a security bypass. The live harness now performs one real positive completion and checks deterministic rejection by the production decoder of a synthetic copy whose Tool name is changed to an unregistered sentinel. Commit: `a82c3d11cfcacc9e329e86770b61dfaf5796e49d`. Updated live rerun, Ruff and compileall remain pending. CU-GGUF.2 remains OPEN / BLOCKED.

---

## 2026-12-06 — GGUF live Gemma fenced-JSON correction (RETEST PENDING)

Developer's local run: 34 passed, 1 failed, 15 subtests passed in the focused suite; Ruff and compileall passed. The sole live failure was the model wrapping its otherwise expected Tool Intent JSON in one standalone ```json Markdown fence. The unchanged strict Provider decoder rejected that wrapper.

Committed correction: GGUF-only response normalization removes exactly one complete standalone JSON fence before the unchanged decoder. It does not repair JSON or accept preambles/trailing prose, other fence labels, incomplete wrappers or embedded fences. Prompt now explicitly forbids Markdown formatting. Added unit tests for allow/reject cases. No shared decoder, trusted Registry, Request-bound admission or execution behavior is weakened.

Retest is pending; do not mark CU-GGUF.2 validated until focused pytest, Ruff, compileall and the repeated live Gemma run pass. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — ADR-138 architecture revised to ordinary GGUF text completion (SOURCE IMPLEMENTED; VALIDATION PENDING)

The GGUF Computer Use path now uses ordinary chat completion on the existing unmodified llama-server. MyAgent validates the trusted Tool Intent contract, projects allowed Tool names and closed argument schemas into bounded prompt text, and does not send an engine-side `response_format`/grammar constraint. The raw assistant response remains untrusted and must pass the existing response decoder, trusted Tool Schema Registry, Request/Session provenance and Request-bound admission before the existing consumer/approval/action path can proceed.

Backend source changes are committed:
- `backend/agent/inference/gguf_computer_use_inference.py` — `GGUFTextCompletionAdapter` prompt projection and no engine-side response_format.
- `backend/api/native_inference.py` — endpoint contract documentation.
- `backend/tests/test_gguf_computer_use_inference.py` and `backend/tests/test_gguf_computer_use_live.py` — text-completion transport/live-test expectations.
- ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md` — revised decision and acceptance steps.

No inference-engine source/pin/build/manifest/verifier change, custom fork or replacement binary. Existing Gemma 3 4B IT and the already-selected llama-server remain the live target. Local pytest/Ruff/compileall and real-model live test have not yet been run after this change; no validation PASS is claimed. CU-GGUF.2 remains OPEN / BLOCKED pending developer-local evidence and integrated admission regression.

Canonical details: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-138), `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/history/VALIDATION_LOG.md`.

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

## 2026-12-06 — ADR-138 live test rerun confirms Gemma grammar/prompt prefix mismatch (FAIL; blocked)

The developer reran the live Gemma 3 4B IT test with model/server environment variables populated. It ran rather than skipped; server startup, private-UDS health readiness and request delivery succeeded. The positive completion failed with HTTP 400 before generation: stderr says `common_sampler_init: error initializing grammar sampler`; grammar expects `<start_of_turn>model\n` but the actual generation prompt ends `<start_of_turn>model ` (space). The negative schema control did not run. This reproduces the pinned runtime's template/grammar prefill incompatibility, not a schema pass. The extracted template has zero literal `json_schema` mentions, which is not conclusive proof of schema handling. Next: build upstream PR #31862 in an isolated source/build tree, inspect parser/template behavior and rerun positive plus negative controls. No source pin/build lock/manifest/verifier changes; no signed app acceptance. CU-GGUF.2 / ADR-138 remains OPEN / BLOCKED.

---
## 2026-12-06 — ADR-138 developer Ruff and template extraction follow-up (PARTIAL PASS; LIVE GATE PENDING)

Developer-reported targeted Ruff now passes. The selected Gemma 3 4B IT Q4_0 GGUF template was safely extracted as inert text (GGUF v3, 1,322 UTF-8 bytes; SHA-256 6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59). It contains zero literal json_schema mentions, which is not sufficient to conclude whether the template/parser integration consumes schema data; it was not executed. Earlier focused pytest reported 21 passed, 1 skipped, 1 warning and 5 subtests; compileall completed without diagnostics. The live test has not yet been rerun with the now-confirmed environment variables. Candidate parser compatibility, live positive/negative schema enforcement and signed app-bundle verification remain pending. The llama.cpp pin and strict Tool Intent contract remain unchanged; CU-GGUF.2 / ADR-138 is OPEN / BLOCKED. See Validation Log and docs/protocols/LOCAL_GGUF_INFERENCE.md.

---
## 2026-12-06 — ADR-138 acceptance tooling source implemented (LOCAL VALIDATION PENDING)

The CU-GGUF.2 acceptance gate now includes bounded, inert extraction of the exact GGUF chat template and a live positive plus conflicting-schema negative control. A local runbook covers template review, isolated candidate build, immutable source/submodule/toolchain/artifact evidence and signed app-bundle verification. No template execution, strict-schema relaxation, unconstrained retry or llama.cpp pin promotion was introduced. The existing source pin remains unchanged. Parser pytest/Ruff/compileall, candidate build, live strict-schema pass and signed app-bundle verification are pending; CU-GGUF.2 remains OPEN / BLOCKED. Details: ADR-138, docs/protocols/LOCAL_GGUF_INFERENCE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — ADR-137 Gemma 3 inventory focused validation PASS (developer-reported)

The developer reports local macOS/Python 3.14 focused validation from `backend/`: **23 pytest cases passed, 6 subtests passed in 0.24s**; targeted Ruff **All checks passed!**; targeted compileall completed without diagnostics. One non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias remains. This closes only the focused inspector/package inventory synthetic regression, lint and compile gates. Real Gemma architecture/tensor reconciliation, converter feasibility, tokenizer behavioral parity, Core ML conversion/load/generation and ANE execution remain unaccepted. LGCF-ANE-T1 remains **PARTIAL / BLOCKED**. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 upstream patch reviewed; pin update held (NOT ACCEPTED)

The upstream llama.cpp PR #31862 is not yet proven to preserve strict JSON Schema enforcement for the selected Gemma 3 4B IT model. Its chat-template path clears output-format grammar when the template returns no grammar text; a template that does not consume the `json_schema` input may therefore lose the constraint. The candidate merge commit is 1,184 commits ahead of the current pin. No source pin, build lock, bundled manifest or verifier change has been made. Next gate: isolated candidate build, inspect the exact Gemma template, run strict-schema positive and negative controls, and verify the rebuilt signed app-bundle runtime. CU-GGUF.2 remains OPEN / BLOCKED.

Canonical details: ADR-138 in `docs/03_ARCHITECTURE_DECISIONS.md`; `docs/protocols/LOCAL_GGUF_INFERENCE.md`; evidence in `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 Gemma 3 architecture metadata inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The bounded GGUF inspector now captures selected Gemma 3 architecture metadata and a sliding-window pattern fingerprint from pinned llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`. Managed package compatibility reports/completion markers persist these fields. Synthetic regressions were added; local pytest/Ruff/compileall remain pending. Source/test commit: `33cc2531a5bfb0243c814e1bb0696ff449d0e8da`. This is inventory-only and does not approve a converter or Core ML/ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED. See `docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md` and the compatibility matrix.

---

## 2026-12-06 — CU-GGUF.2 live strict-schema blocker diagnosed (UPSTREAM FIX IDENTIFIED; NOT ACCEPTED)

The latest developer-reported local validation passes the focused API/inference pytest (**14 passed, 5 subtests**), targeted Ruff and targeted compileall. The opt-in live Gemma 3 4B IT test still receives HTTP 400 before generation. Captured llama-server stderr and inspection of the exact pinned source identify an upstream JSON Schema grammar-prefill/chat-template mismatch: the generated grammar expects `<start_of_turn>model\\n`, but the generation prompt ends in `<start_of_turn>model `.

Upstream llama.cpp PR [#31862](https://github.com/ggml-org/llama.cpp/pull/31862), merged as `57577675aaefbc37119e7246f526843af2f44836`, moves JSON Schema handling through the chat-template parser. The project pin `620d2225cc436ab0b001e3200e590e3b286ef9ab` predates this fix. The MYAGENT strict schema and fail-closed error contract remain unchanged. A controlled source-pin/build-lock/manifest/verifier update and rebuilt signed runtime are required before live acceptance can be retried. Current candidate-binary success is not implied; CU-GGUF.2 remains OPEN / BLOCKED.

Canonical detail: `docs/protocols/LOCAL_GGUF_INFERENCE.md`; exact local evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — ADR-137 T1 reference-model decision: Gemma 3 4B IT (SELECTED; FEASIBILITY BLOCKED)

Gemma 3 4B IT, represented by `gemma-3-4b-it-q4_0.gguf`, is now the sole LGCF-ANE-T1 reference target and replaces Phi-4-mini Q8_0. Developer-reported inventory: SHA-256 `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2`; size 3,155,051,328 bytes; architecture `gemma3`; GGUF v3; 444 tensors (F32:205, F16:1, Q4_0:238); tokenizer metadata model `llama`, vocabulary 262,144, BOS=2/EOS=1/padding=0/unknown=3. The documentation environment did not independently access or re-hash the model. This decision selects the feasibility target only: no converter, conversion profile, tokenizer equivalence, Core ML conversion/load/generation or ANE execution is approved. LGCF-ANE-T1 remains PARTIAL / BLOCKED. See ADR-137 and the LGCF-ANE-T1 compatibility matrix.

---

## 2026-12-06 — DRX-01.5 contract/docs and delivery complete (FOCUSED SOURCE VALIDATION PASS; LIVE RUNTIME ACCEPTANCE OPEN)

DRX-01.1 through DRX-01.4 are implemented on `main`; DRX-01.5 documentation/delivery synchronization is complete. The Runner relays bounded framed streams to the sandbox-inheriting OfflineRuntimeClient; Helper uses the existing XPC stage and Runtime Output APIs; Backend streams wheel input and reconstructs validated Runtime Output only in Backend-owned private temporary storage. Backend does not directly access App Group stage/output files in these two paths. Developer-reported local Backend evidence: **21 unittest tests passed**, targeted Ruff passed, targeted compileall completed without diagnostics. Runner scheme/XCTest evidence for the relay/framing work is separately recorded in the Validation Log.

Documentation commits:
- Contract: `156500465a4bc72bf2e802e13819660a3e499ab8`
- System architecture: `230546b7d0d0c0f595fdd2178deeccb58de05b36`
- Project context: `ca911a09b442c1ac117952515ab01a092ccb7471`
- Changelog: `a492a34f793108f1396dfeb00de159ee387ed782`
- Backend validation evidence was recorded in Validation Log commit `7997332bfb1743b6c512b426b6b50e37878e1710`.

This supersedes earlier DRX-01 entries in this context that described implementation or focused validation as pending. Signed end-to-end Runner→Helper→XPC streaming and a real Diffusers installation remain unvalidated runtime acceptance gates; no installation, activation or Release/Profile execution acceptance is claimed. Canonical contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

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

## 2026-12-06 — CU-GGUF.2 live request diagnostic correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer's first real Gemma 3 4B IT Q4_0 run reached the candidate llama-server's private-UDS health endpoint, then the chat-completions request returned HTTP 400. The focused API/inference selection reported 12 passed, 1 failed, 5 subtests passed; Ruff found an import-order issue in the live test; compileall completed without diagnostics. The inference adapter now reads upstream error bodies within the existing 8 KiB cap and attaches status plus a normalized 512-character maximum diagnostic to the internal exception. Public API errors remain the stable `gguf_tool_completion_failed` code and do not expose server text. The live test reports bounded details, and a regression checks extraction plus child cleanup. Commits: `764b288c8745aec570325b6b95993c8a86da807e`, `f1caca5785f0677594daeec6e0b8da45d46b659a`, `5ede0b6a0b8313eeb5ed9c0894c690c58b25a44d`. Local revalidation and successful strict-schema live completion remain pending.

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

## 2026-12-06 — DRX-01.3 Backend focused validation PASS (developer-reported)

Developer supplied successful local macOS validation from `backend/`: exact command `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v && ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py && python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py`. Results: **18 tests OK**, Ruff **All checks passed!**, compileall completed without diagnostics. No ResourceWarning appeared in the revalidation. Validation Log entry committed as `3f0bba9b63ae174d4b22fd453185eccd1e69f022`.

DRX-01.3 focused Backend local gate is PASS (developer-reported). Signed Runner→Helper→XPC streaming smoke and a real Diffusers installation remain separate, unvalidated acceptance gates.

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

GGUFCompatibilityInspector now derives expected storage byte lengths for known GGML types from a pinned upstream layout revision, validates block divisibility and known tensor data-region bounds/overlaps, and explicitly marks unknown types as incomplete. Managed package reports persist storage sizes and layout status. Synthetic tests were added; local pytest/Ruff/compileall remain pending. No real-model, converter, Core ML or ANE acceptance is claimed. See `docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md`, the compatibility matrix and `docs/history/VALIDATION_LOG.md`.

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

Developer-reported macOS local evidence confirms the corrected UDS transport regression (**1 passed**), combined API/inference pytest selection (**12 passed, 5 subtests passed, 0 failures**), targeted Ruff (**All checks passed!**) and targeted compileall (no diagnostics). One non-failing AnyIO deprecation warning remains. This closes only the focused validation gates; full Backend validation and live packaged llama-server/real-GGUF interoperability remain pending. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 managed GGUF compatibility inventory integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing consent-gated package_type=gguf downloader now runs GGUFCompatibilityInspector after the unchanged GGUFMetadataParser gate. It persists a serialized tensor/tokenizer inventory (16 MiB maximum) with each GGUF metadata entry in the completion marker and task result. Inspection/report-bound failures prevent completion-marker publication. Synthetic regressions cover persistence and duplicate-tensor rejection. No model is downloaded by this change; no family/converter is approved and ready/generation remain false. Local Backend pytest, Ruff and compileall have not been run in this environment. See the LGCF-ANE-T1 matrix and validation log.

---

## 2026-12-06 — CU-GGUF.2 UDS transport fixture focused pytest PASS

Developer-reported macOS local pytest confirms the corrected UDS transport regression (**1 passed**) and combined GGUF Computer Use API/inference selection (**12 passed, 5 subtests passed, 0 failures**). One non-failing AnyIO deprecation warning remains. This closes the focused pytest gate only; no new Ruff/compileall result is claimed, and live packaged llama-server/real-GGUF interoperability plus full Backend validation remain pending. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — DRX-01.2 Helper stream adapter source implemented (LOCAL VALIDATION PENDING)

The signed OfflineRuntimeClient now consumes the Runner's bounded big-endian request frame, streams wheel payload bytes in bounded chunks through the existing XPC prepare/write/verify APIs, enforces exact EOF and attempts XPC stage discard on transfer failure. Runtime Output collection now emits a framed validated manifest followed by manifest-ordered file bytes read through existing XPC chunk APIs, verifying per-file SHA-256 while streaming. Helper-side App Group wheel source and output materialization code has been removed. Shared framing/aggregate-payload helpers and RunnerTests regressions were added. Source commits: `cfa41ac3b135a71326e5a61f99d95b9e8cca5759`, helper cleanup `c6ad8e12e6c3c6102527c43fb3d955b8ddbed367`, `6a49c9f9ee57093aec9f91a32b71aeca522289f3`, `b6ce73bd088a3a91a94da13735e12794dfc7ed1a`. Local macOS build/XCTest is pending. DRX-01.3 Backend integration remains necessary before the combined protocol is operational; signed live XPC streaming and real Diffusers installation are not validated.

## 2026-12-06 — CU-GGUF.2 UDS transport test-double correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Corrected the inference regression fixture to capture httpx.AsyncClient constructor arguments through a factory side effect. The test now verifies the exact UDS transport passed to the client without changing production inference behavior. Source commit: c3eb53d6ce756fd59d3e2814db69fe94cec8e685. Developer-local focused pytest/Ruff/compileall remain pending; real llama-server/real-GGUF acceptance remains open. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — DRX-01.1 Runner streaming relay local validation PASS

Developer-reported macOS command `cd desktop && xcodebuild -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' test` completed with `** TEST SUCCEEDED **`. The full RunnerTests suite passed, including DRX-01.1 framing, input-bound and output-limit regressions. Validation evidence and scope limitations are recorded in `docs/history/VALIDATION_LOG.md`; the changelog is updated. This closes only the focused Runner XCTest gate. DRX-01.2 Helper stream adaptation and the remaining DRX-01 work are pending; live signed XPC streaming and real Diffusers installation are not validated.

## 2026-12-06 — CU-GGUF.2 bounded response streaming (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GGUF Computer Use completion adapter now consumes the llama-server response through HTTPX streaming and enforces an 8 KiB decoded response-body limit before JSON parsing. It stops reading immediately when the accumulated body exceeds the limit, maps malformed UTF-8/JSON to the existing stable invalid-response reason, and retains the separate assistant-content byte ceiling. A regression verifies early stream termination and process cleanup; cancellation test doubles now use the streaming API. Source commit: cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73. Local Backend unittest/Ruff/compileall remain pending; live llama-server/real-model acceptance remains open. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — DRX-01.1 Runner streaming relay source implemented (LOCAL VALIDATION PENDING)

Implemented the Runner-side bounded streaming relay in `desktop/macos/Runner/AppDelegate.swift`: four-byte big-endian header framing, 64 KiB stdin forwarding, exact aggregate wheel payload length enforcement (2 GiB maximum), command-specific zero-payload enforcement, direct stdout streaming under the existing Runtime Output/manifest-derived cap, concurrent stderr draining (4 KiB), and preservation of fixed helper/signature/Team ID/App Group/stage-ID/timeout controls. Added Runner XCTest coverage for frame-length parsing and input/output bounds in `desktop/macos/RunnerTests/RunnerTests.swift`. The Helper still needs DRX-01.2 framing support, so this is not yet end-to-end operational. Local macOS build/XCTest pending; no PASS claimed.

---

## 2026-12-06 — CU-GGUF.2 repeated-cancellation cleanup focused validation PASS

Developer-reported macOS Backend evidence now confirms the latest process-cleanup regression: **11 pytest tests passed, 5 subtests passed**, targeted Ruff passed (All checks passed!), and targeted compileall completed without diagnostics. Pytest emitted one non-failing AnyIO PytestRemovedIn10Warning for the deprecated CallSpec2 alias. This evidence validates only the named GGUF Computer Use API/inference selection; full Backend validation, live llama-server/real-GGUF interoperability and overall Computer Use acceptance remain outstanding. Exact commands and evidence: docs/history/VALIDATION_LOG.md. Source commit: 62b204b2f35e46b20b5eb0035d969e35f85ab5b0.

---

## 2026-12-06 — DRX-01 Diffusers XPC streaming-boundary batch registered (IMPLEMENTATION NOT STARTED)

Registered the bounded implementation contract for removing Backend's direct App Group filesystem dependency from Diffusers wheel transfer and Runtime Output collection. The batch reuses the existing Runner relay, OfflineRuntimeClient XPC APIs, Worker staging/output and validation gates; it does not redesign XPC or relax sandbox/entitlements. Five tasks: DRX-01.1 Runner streaming relay; DRX-01.2 Helper stream adapter; DRX-01.3 Backend stream integration; DRX-01.4 focused Backend/Runner regression coverage; DRX-01.5 documentation, local validation evidence and delivery. Contract: docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md, section “DRX-01 — Diffusers XPC streaming-boundary closure”. Source implementation and local validation have not started; no PASS is claimed.

---
## 2026-12-06 — CU-GGUF.2 API boundary regression source added (LOCAL VALIDATION PENDING)

Added `backend/tests/test_gguf_computer_use_api.py` covering strict request-field rejection, fail-closed bundled runtime and llama-server verification, exact inference-option forwarding, and stable HTTP error mapping. Extended `backend/tests/test_gguf_computer_use_inference.py` with graceful-termination timeout escalation coverage (SIGTERM → SIGKILL → reap). Source commits: `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`, `dba0440810c3da9b00f977f3ef12da1f68ea8410`, `184cfd7834e10600477df09f152f4997e348347`. These new tests have not been executed in the developer's local Backend environment; no PASS is claimed. Run the exact command recorded in `docs/history/VALIDATION_LOG.md`. Real llama-server/model acceptance remains open.

---

## 2026-12-06 — CU-GGUF.2 focused Backend + Desktop regression validation PASS

Developer-reported local evidence now covers both focused layers: Backend **50 pytest cases + 7 subtests**, targeted Ruff and compileall PASS; Desktop **44 Flutter tests**, targeted analyzer with no issues, and clean `git diff --check`. The Desktop source corrections were validated by the reported test/analyzer run. A Dart formatter run was not reported. Full Backend/Desktop suites, live llama-server/real-model interoperability and overall Computer Use acceptance remain outstanding. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS

- Developer-local focused pytest: **50 passed, 7 subtests passed** across GGUF inference, Provider Tool capability profile resolution/negotiation, and Provider runtime factory.
- Targeted Ruff: **All checks passed** after the final import-spacing and unused-import corrections.
- Targeted compileall: completed without diagnostics.
- Recorded the non-failing AnyIO pytest deprecation warning and the exact validation sequencing in `docs/history/VALIDATION_LOG.md`.
- The batch contains narrow input-type/error-handling, cancellation cleanup, timeout compatibility and lint/test-maintenance corrections; it does not broaden protocol or execution authority.
- Full Backend, Desktop/Flutter and end-to-end Computer Use acceptance remain outstanding.

---

## 2026-12-06 — LGCF-ANE-T1 (PARTIAL / BLOCKED)

Added the separate bounded GGUF compatibility inspector and 10 synthetic-fixture tests (implementation commit f28d1a58a03650e489414945add20b7695749244). No real model, conversion or ANE execution has been validated. The earlier Unsloth candidate is superseded; Phi-4-mini Q8_0 and the pinned external converter remain exploratory, and the converter is not approved. Details: docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md and docs/backend/GGUF_COMPATIBILITY_INSPECTOR.md. Validation: docs/history/VALIDATION_LOG.md.## 2026-12-06 — Diffusers install failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The approved Direct PyPI Diffusers install path now preserves only bounded allowlisted failure reason codes across the post-consent acquisition/XPC boundary instead of collapsing every exception to `RUNTIME_INSTALL_FAILED_AFTER_APPROVAL_CONSUMED`. The allowlist includes Diffusers wheelhouse and Offline Runtime XPC reason namespaces; arbitrary exception text, paths and secrets remain redacted. Regression tests cover direct reason preservation, exception-chain traversal and fallback redaction. This is diagnostic visibility only: no retry, consent, trust, download, sandbox, execution or publication gate is relaxed. The currently failed operation cannot be retroactively diagnosed; a fresh explicit approval will be required to exercise the corrected path after local validation. Developer-reported focused provider pytest/Ruff PASS: 41 passed, 7 subtests, one non-failing AnyIO deprecation warning; Ruff passed. Targeted compileall, full Backend suite and real Diffusers install remain pending.

Source commits: `ac65b5fef013448cb8f413a8e197addf72800bf1`, `157bcba4ee62b88c99b334ce5f58b5cbb2364fe9`, `71dd22ce62d2bf43cf37e190cab6d96e78d296ab`.

---

## 2026-12-06 — CU-GGUF.2: existing and new GGUF Providers enabled for CU-I (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

New Local GGUF Providers are registered with the reviewed `llama_cpp_chat_completions` protocol and CU-I strict structured-output mode. Before Chat or Settings presents providers, Desktop automatically upgrades each eligible legacy GGUF provider in place only when its Provider type, canonical GGUF endpoint and model package path match. The upgrade preserves the Provider ID and package path, adds the exact model ID/protocol/adapter/tool endpoint, and synchronizes the optional mmproj and text/vision capabilities. A different model path or non-GGUF Provider is not overwritten.

Computer Use proposals run through the verified bundled llama-server and return only constrained JSON. The existing CU-I response decoder, Request/Session provenance, durable admission and TrustedProviderToolConsumer remain the only Tool execution path. Ordinary GGUF chat stays on llama-cli. Local Backend/Flutter validation and real-model acceptance remain pending; no PASS is claimed. See ADR-136 and the local GGUF / Computer Use contracts.

---

## 2026-12-06 — CU-GGUF.2 local Computer Use transport (SOURCE COMMITTED; VALIDATION PENDING)

GGUF Local Providers in the Text & conversation specialty now use CU-I's strict structured-output route over the verified bundled llama-server. Backend-owned JSON Schema constrains the response; the resulting proposal still passes through the existing CU-I provenance, admission and trusted consumer path. The per-interaction server is loopback-only, API-key protected, single-lease and cleaned up on completion, failure or cancellation. Ordinary GGUF chat remains on llama-cli. Local validation and real-model acceptance are pending; no PASS is claimed. See ADR-136, LOCAL_GGUF_INFERENCE.md and COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-05 — Runner capability stdout banner handling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now accepts the exact Flutter Debug VM-service localhost banner only when it is the first line preceding the single machine-readable capability JSON line. Unexpected stdout remains fail-closed. Regression tests cover the known banner and arbitrary noise. No readiness, installation, trust or activation gate was relaxed. Local Python validation is pending.

---

## 2026-12-05 — Runner-owned Offline Runtime helper relay (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-checkout Backend no longer launches the App-Sandbox-inheriting OfflineRuntimeClient directly. Capability checks use the Runner-hosted diagnostic; transfer, discard, fixed Worker command and output-collection operations use a bounded fixed-command Runner CLI relay. Runner resolves the embedded helper and App Group container from its own signed app bundle and launches the helper as its child, restoring the required inherited-sandbox parent relationship. The Backend still validates reviewed wheel bytes, request/response contracts, cancellation, deadlines and collected output. This changes only the process launch boundary: it does not prove package execution, network denial, installation, Registry publication, activation, publisher identity or Release/Profile readiness. Local Backend and macOS validation remain pending. See ADR-135 and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-05 — Diffusers XPC readiness diagnostic propagation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The signed OfflineRuntimeClient capability probe now preserves a bounded readiness failure code across Backend and the Direct PyPI Diffusers review API. Desktop validates and displays the code when the candidate remains non-installable, distinguishing helper availability, probe/process/response failures, staging and Worker readiness, sandbox/inheritance, network entitlement, and managed-CPython readiness. `execution_available()` remains a strict boolean wrapper over the exact same fail-closed diagnostic result; approval-time recheck and one-time consent consumption are unchanged. No installation or security acceptance is inferred. Local Backend/Flutter validation and target-macOS XPC acceptance are pending. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-05 — Diffusers metadata-only review contract correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now accepts a structurally valid Direct PyPI Diffusers review when the backend correctly reports `review_metadata_complete=false` and `installable=false` because the signed XPC Worker capability is unavailable. The candidate remains visible as reviewed but non-installable; the Install action stays disabled. Other Direct PyPI runtimes still require their existing installability state, and malformed installability values remain rejected. No backend readiness gate, publisher-trust claim, download path or installation authority was relaxed.

Source commits: `f48dd9f5ce249307a1db768a4557110d50c3a2c3`, `415e5dc1d3fae1866d93f1c6a2a0935c7dbc517d`, `5aacc70ec43612ee9156a05852f4026dceedddb6`, `92928ca636a3a9bcb2a7ba5946e6483e69b4e32a`. Desktop focused test and local macOS validation are pending; no PASS is claimed.

---

## 2026-12-05 — ADR-080 CU-I.8 focused local validation PASS

Developer-reported local Backend validation from `backend/` now passes for the focused three-route ingress convergence slice: pytest **39 passed, 9 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`; the five-file targeted Ruff command reports **All checks passed!** after a single import-formatting correction; and targeted compileall completed without diagnostics. Test contract correction commit: `54431bdec2920c416429eb63fc2dbc3befec99d6`; formatting-only Ruff correction commit: `1bd4572f315434ef290e0f3124e767e8f9246e60`. This closes the focused local CU-I.8 pytest/lint/compile gates only. Live Provider compatibility, integrated end-to-end routing and full ADR-080/CU-H acceptance remain open. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-05 — ADR-080 CU-I.8 shared ingress convergence (SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS)

Mediator proposals now enter `ProviderToolResponseIngress.admit_mediator_intent`; trusted mediator profile and current primary Session provenance are reconstructed and verified before the common canonical intent validation and Request-bound admission function. Native, strict structured-output and mediator route regressions now exercise real Request-bound admission and the existing TrustedProviderToolConsumer. Negative coverage includes disabled mediator, profile drift, timeout, cancellation, one-shot retry prevention, deadline expiry and bounded/redacted projection. Existing RequestWorker tests cover return of Tool Results to the exact primary Provider/Model.

Relevant source commits: ingress `65358db7` (shared provenance path and decoder/mode binding); mediator orchestrator `79c2c6a4`; AgentContainer composition `b37961c9`; three-route integration tests `243914b3`; mediator ingress provenance and route-mode tests `c01e4db4`. Developer-reported focused pytest (39 cases, 9 subtests), targeted Ruff and compileall are PASS as recorded in `docs/history/VALIDATION_LOG.md`. Live Provider acceptance and integrated remote routing remain open; no full ADR-080 or CU-H acceptance is claimed. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and `docs/roadmap/CURRENT_PHASE.md`.

---

## 2026-12-05 — CU-I.7 Request-bound route disclosure source implementation

The route selected by Backend during each Computer Use Provider interaction is persisted in Request state and exposed through Task status with Request/Session/iteration/interaction identity. Desktop Task Execution Viewer displays only this evidence; it does not infer active routing from Provider preferences. Native, strict structured-output, mediator and unavailable outcomes are explicit; unavailable reasons use an allowlist. Focused Backend regression source is committed, but local validation is pending. CU-I.7 remains partial; integrated/live routing and full ADR-080/CU-H acceptance remain open.

---

## 2026-12-05 — Diffusers Debug-only XPC execution bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The native OfflineRuntimeService now compiles Worker command/output execution as available only under Swift `DEBUG`; Release/Profile builds retain the hard-disabled gate. The Service advertises `execution_enabled=true` only when its staging container is available and the Team-signed Worker passes the current sandbox, inheritance, no-network and managed-CPython readiness probe. Its explicit capability status is `worker_verified_debug_execution_enabled`.

Backend no longer relies on a process-wide unconditional Diffusers execution constant. Before a Direct PyPI review can become approvable, it launches the app-bundled signed OfflineRuntimeClient capability probe and requires the exact Debug status, bounded response schema, successful Worker response, App Sandbox + inheritance, `network_client_enabled=false`, and `managed_python_probe_status=ready`. The review defaults to non-installable; the same capability is rechecked before consuming consent and beginning installation. Missing helper, Release build, malformed response or any failed diagnostic remains fail-closed.

No environment-variable bypass, arbitrary command/argument path, public debug CLI bypass, unsandboxed fallback, or production gate was added. Existing verified wheel transfer, pinned CPython, fixed create → install → validate sequence, output manifest validation and Installer-owned publication remain the only path. PyPI metadata digests still do not establish publisher identity. No real installation or target-macOS acceptance is claimed.

**Source commits:** `569ed38017aa98b8f934e31c4c9394dda35de23a`, `fac816f04975255031940a0b09d44e0b66254867`, `e99875018d11c0070f2ed2f5bd59c684673f3eef`, `be2c1f0f926eeace24192379534262ded16f4c95`, `205029a76ccd030d8feb0f7440076d98d2b0a6df`, `6c7f99746b10b3bae8ecaca109c3803089a36811`. Regression source commits: `edaed84ffc4261afbafa4cfd27d646b1ddcc810e`, `79dbb54297cda818bf6b609e604fec23f6efd996`, `d5b6691e8d108edefb7184988c6b98dd3f12792a`, `91b44b8ba865a93a65924862c6e75fa4fb955f61`, `c362a6de5a9989e288c42570740cfd0d310ef4bf`.

**Validation pending:** local Backend unittest/Ruff/compileall, clean macOS Debug build, Runner XCTest, strict codesign/entitlement inspection, Runner-hosted capability probe, and a real in-app PyPI download → offline XPC install → Installer publication/import validation.

---

## 2026-12-05 — CU-I.7 focused Desktop validation PASS (developer-reported)

Developer-local macOS run confirms **8/8** tests pass across `computer_use_tool_route_policy_test.dart` and `computer_use_tool_route_screen_test.dart`; targeted Flutter analysis reports no issues and `git diff --check` is clean. The formatter check was not included. This is focused Desktop validation, not integrated/live CU-I.7 acceptance. Request-bound active-route diagnostics and full ADR-080/CU-H acceptance remain open.

---

## 2026-12-05 — CU-I.7 widget viewport fixture correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Both focused Computer Use route-screen widget tests now set a deterministic 1200×1800 logical viewport and reset test view metrics after each case. This addresses the likely lazy-ListView/offscreen-child cause of the missing mediator key and load-error text in the developer rerun. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. This remains a hypothesis-driven test-fixture correction until local Flutter revalidation passes; CU-I.7 is not PASS and Request-bound active-route diagnostics plus integrated/live acceptance remain open.

---

## 2026-12-05 — CU-I.7 Desktop widget test dependency isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Computer Use route settings screen now accepts optional Provider loader/updater callbacks; production continues to use ProviderDefinitionService. The focused widget test uses in-memory Provider fixtures and verifies the exact mediator Provider/model configuration without relying on the service process-global HTTP client. A recoverable Provider-load failure regression was added. Source commit: `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`; test commit: `0128dce298ab45e4ce34768a4be7799418064061`. Local Flutter format/test/analyzer validation remains pending. Active-route Request-bound diagnostics and full CU-I.7/ADR-080 acceptance remain open.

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

## 2026-12-04 — Diffusers Worker probe diagnostics source checkpoint

Added read-only structured diagnostics to the macOS XPC Worker capability probe. The diagnostic distinguishes Service-side Worker process launch/timeout/exit/response failures, effective Worker entitlement inspection and sandbox/network values, and managed CPython bundle/startup outcomes. Only fixed allowlisted codes, booleans and bounded status values are returned; no raw errors, paths, environment values or arbitrary process output are exposed.

This change does not enable Worker command execution or package installation. Swift and Backend execution gates remain false. Clean macOS build, Runner XCTest and a fresh sandboxed Runner capability probe are pending. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, the Diffusers implementation plan and Validation Log.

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

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. Ruff initially reported 9 findings; all corresponding source corrections are committed on `main`, with targeted Ruff and post-correction pytest reruns pending; repository-wide compileall completed successfully; full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

CU-I.2 uses the four existing reviewed native adapter pairs and adds shared provenance-bound ingress/admission regression coverage. ProviderBridge, RequestWorker and TrustedProviderToolConsumer remain the only production transport/consumer chain. Focused local pytest is PASS (85 tests, 11 subtests, one non-failing AnyIO warning); Ruff remains FAIL with 9 findings pending correction; repository-wide compileall is PASS. No full Backend, live Provider, Desktop or CU-H PASS is claimed.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation PASS

Developer-reported local macOS evidence for the current CU-I.1 implementation: the focused eight-file Backend pytest selection passed **104 tests** with one non-failing AnyIO deprecation warning; targeted Ruff reported **All checks passed!**; and targeted compileall completed without reported errors. This is focused CU-I.1 validation only, not full Backend, Desktop, live Provider or overall ADR-080 acceptance. Exact commands and limitations are recorded in `docs/history/VALIDATION_LOG.md`. CU-I.2 native route consolidation is the next bounded slice.

---

## 2026-12-04 — Ordinary ChatGPT Web Provider images in Chat (SOURCE COMMITTED; VALIDATION PENDING)

The active generic Web Provider answer path is `ProviderBridge.respond` with request-specific response markers and the normal execution transport, not the retired `chat`/`question` modes. Desktop now captures a bounded stable assistant-turn HTML snapshot for ChatGPT only when visible HTTPS image nodes are present and returns it separately as `presentation_html`; the original `response` text remains authoritative for request-marker and output-contract validation. Backend uses passive presentation HTML only after text validation and only for text-format display. The existing ConversationTimeline/RichResponseRenderer sanitizes the HTML and renders images in their original order. Structured outputs, Action validation/execution, Request Lifecycle, request identity and generated-image asset handling are unchanged. Desktop: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend: `e28bd0b70f25f7cd963080c498538c402cd073d9`. Regression tests committed; local validation and live Provider smoke test remain pending.

---

## 2026-12-04 — Diffusers Install remains disabled until native XPC acceptance

The ordinary in-app Diffusers acquisition path is official PyPI → reviewed wheel download and SHA-256 verification → signed XPC Worker → validated Installer publication. However, the native XPC Service still reports `execution_enabled=false`. Backend now mirrors that hard gate with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`; candidate review remains visible but non-installable, approval is rejected before consuming consent, and Desktop explains why Install Diffusers is disabled.

Do not enable either Backend or Swift execution gate until live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS install/recovery acceptance pass.

Backend gate commit 0881530987aaf1020239310291a60b52982b9fdb; Desktop gate commit fa59ed8a4c1ef40d6334c5f5344c35cadd825795; documentation commit 4ac62f45913a3271e210eef2f4200c70345cf7d2. Local validation pending.

---

## 2026-12-04 — Diffusers Direct PyPI → XPC Worker → Installer handoff (SOURCE + FOCUSED BACKEND VALIDATION PASS; LIVE ACCEPTANCE BLOCKED)

The primary in-app Diffusers Install workflow follows official PyPI → exact wheel download/size/SHA-256 verification → signed XPC Worker fixed Create/Install/Validate sequence → manifest-verified Runtime-output handoff → Installer-owned private staging → existing atomic inactive Registry publication. The consent provider passes the collected Worker output to `RuntimeManifestV2Installer.install_diffusers_wheelhouse_runtime_output()`; the Installer revalidates and copies the manifest-bound tree before publication. XPC transfer compares copied wheel bytes with the exact reviewed release inventory before any Worker package command. The separate `offline_bundle` import remains distinct.

Developer-reported focused Backend validation: the consent provider, consent workflow and Diffusers Runtime Installer pytest selection passed **86 tests**, with **1 non-failing AnyIO deprecation warning** and **4 subtests passed**. Exact command and scope are recorded in [Validation Log](history/VALIDATION_LOG.md).

The Worker is pinned to CPython 3.14.10; Direct PyPI acquisition is therefore limited to CPython 3.14. PyPI metadata digests do not prove publisher identity; UI and Registry retain `publisher_identity_verified=false` / `signed_candidate_bound=false`. Keep Swift `workerExecutionEnabled=false` and Backend `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED=false` until live signed macOS XPC execution, effective sandbox/network denial, workspace confinement and real installation/recovery acceptance pass. Focused source/tests do not prove a real installation, activation, readiness or MPS inference.

Source commit e5a6fdbdffe756d7f3cee66f428980105027481b; regression commit 9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294; documentation commit f1c289a7faefd3cb696bab104e923c6934f4bb90. See the Diffusers implementation plan, Runtime Consent API contract and Validation Log.
---

## 2026-12-04 — ChatGPT response image capture correction (SOURCE COMMITTED; VALIDATION PENDING)

The previous DOM snapshot implementation could remove all images because it measured layout on detached cloned nodes. The bridge now measures the connected original image nodes, copies validated resolved HTTPS URLs into corresponding clones, and selects the full ChatGPT assistant turn before nested markdown elements. The snapshot limit is 256 KiB, and response-source diagnostics distinguish rendered DOM from network text without logging content. Source: `47d6e1c771b965cf1c020a80c68c6dc9218c8967`; diagnostics follow-up: `8a4cc2f4f5347aa2c73dc5f9fe6b71256505a9c5`. Local tests and live Provider validation remain pending.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation checkpoint

Developer-reported macOS evidence: the focused CU-I.1 pytest selection passed **101 tests with 1 warning**; targeted compileall completed without errors; and targeted Ruff reported **All checks passed!** after Ruff's automatic import-spacing correction. The exact whitespace-only correction is synchronized to `main`. Pytest and compileall were run immediately before that final whitespace-only correction and have not been rerun on the corrected commit. This is focused validation only; full Backend and live Provider acceptance remain open. Structured-output and mediator routes remain unimplemented/disabled. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — Desktop ChatGPT response image preservation (SOURCE COMMITTED; VALIDATION PENDING)

Desktop response-only ChatGPT interactions now retain loaded HTTPS images from the stable request-bound assistant DOM, preserving their inline order and surrounding response content. The bridge uses a bounded sanitized HTML snapshot only when valid image elements exist; otherwise it keeps the existing SSE/text path. No Request Lifecycle or execution semantics changed. See `docs/desktop/DESKTOP_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`. Source commit: `2f34739d2d7148701458c3cc247855a834b113c6`; test commit: `fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71`. Local validation and live ChatGPT smoke test are pending.

---

**Main-branch synchronization:** the contract and test files were re-added/verified on current `main` after an intervening main update removed the earlier file paths. Current source commit: `a6e31b7deadcce3bb1a613856cf68ccb2eed9177`; current test commit: `3bb0b92366c4dadca892e034754344bd01fadc55`. Both exact paths were fetched successfully from `main`. This synchronization does not change the validation status above.

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

CU-I.1 contract primitive added on `main`: `ProviderToolIntent` v1.0 wraps the existing ProviderToolCall v1 and requires route origin, Request/Session/revision, primary Provider/Model/fingerprint, active interaction, both task digests and exact Tool schema identity; mediator proposals additionally bind a distinct mediator identity/configuration revision. This is additive and validation-only. Native ingress has not yet been switched to the wrapper; structured-output and mediator routes remain disabled. Local test/lint/compile validation is pending; no PASS is claimed. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — ADR-080 CU-I.0 design contract frozen (DOCUMENTATION ONLY)

CU-I.0 threat model and contract are frozen in `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. It fixes native → strict structured output → explicit mediator → fail-closed routing; requires both primary Request prompt/task digest and bounded projection digest; separately binds mediator identity/configuration; sets one-call/one-intent, 8,192-byte input, 2,048-token output, min(15s, remaining Request deadline), zero automatic retries and cancellation/late-result rules. Existing CU-A through CU-H and trusted execution boundaries remain unchanged. No runtime code, Session schema, Provider eligibility or Tool/Action authority changed. CU-I.0 is design complete; CU-I.1 is pending.

## 2026-12-04 — Web Provider response images in Desktop Chat (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Chat's existing RichResponseRenderer now recognizes URL-backed AsyncImage primitives in provider-owned responses, alongside Markdown and safe HTML images. Images remain in transcript order; there is no four-image cap, safe width/height attributes are retained, and aspect ratio is preserved. Image bytes are fetched by Flutter at display time. This is presentation-only: Provider WebView capture, response envelope, Backend ingress, Request Lifecycle, request identity and Chat persistence are unchanged. Focused regression source covers five images in one response. Local formatter/analyzer/tests and live Provider smoke validation are pending; no PASS is claimed. Details: docs/desktop/DESKTOP_ARCHITECTURE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling plan (PLANNED; NOT IMPLEMENTED)

Added the planning contract `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. The proposed route order is native Provider Tool Calling, strict schema-constrained structured output, explicitly enabled/separately identity-bound mediator, then fail closed. The plan reuses existing Provider Tool contracts/adapters, capability leases, ingress/admission, trusted consumer, Operation approval and RequestWorker/TaskRunner continuation; it prohibits parallel dispatch/execution infrastructure, free-text command extraction, silent fallback and mediator authority. No production code or capability was changed. CU-I is not implemented and CU-H/live runtime acceptance remain open.

## 2026-12-04 — Batch 3 Runtime output receiver validation update

Developer-reported local validation now passes for the Python Runtime-output receiver (compileall, targeted Ruff, 33 focused pytest cases and 13 XPC receiver unittests) and the macOS Runner workspace: the focused manifest/chunk XCTest and the full `RunnerTests` suite both reported `TEST SUCCEEDED`. The manifest-v2 producer now emits the required safe POSIX `mode` field for both files and directories. Exact commands, result bundles and limitations are recorded in `docs/history/VALIDATION_LOG.md`.

This closes only the output-receiver source/test validation slice. Backend still needs to copy the verified App Group Runtime into Installer-owned private staging and connect it to the existing `RuntimeManifestV2Installer` transaction. Effective sandbox/network denial, live signed-XPC package execution, real offline installation, Registry publication/activation, crash recovery and MPS inference remain unproven. Batch 3 remains PARTIAL/BLOCKED; keep `workerExecutionEnabled=false` and `execution_enabled=false`.

## 2026-12-04 — Provider Tool focused test corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Three test-only corrections are committed on `main`: canonical ProviderToolCall argument projection in Anthropic/Gemini response-adapter tests; Provider-specific Session fingerprint fixtures in capability-profile resolver tests; and supported HTTPX request-body decoding in the API Vision test. No production runtime code or Computer Use capability boundary changed. Exact commit SHAs and the developer-reported pre-fix 107-test result are recorded in `docs/history/VALIDATION_LOG.md`. The same focused 107-test pytest selection must be rerun locally against current `main`; no post-fix PASS is claimed.

## 2026-12-04 — Batch 3 focused local validation update

Developer-reported local validation passes for the focused Diffusers offline Installer/verifier/sandbox tests (33 pytest cases), the XPC wheel-staging adapter tests (9 unittest cases), and the macOS Runner workspace XCTest (`TEST SUCCEEDED`). The output-manifest/chunk, manifest decoder and symlink/hardlink inventory regressions passed. The pytest run emitted two non-fatal warnings. See `docs/history/VALIDATION_LOG.md` for exact commands, result bundle and scope limitations.

This does not close Batch 3: signed Helper-to-Backend Runtime output transfer, validation/copy into Installer-owned staging, existing Installer transaction integration, effective sandbox/network denial and real offline install remain outstanding. Keep Worker execution and Registry publication disabled.

**Local Ollama endpoint detail:** ordinary inference continues to use the Provider's /api/generate endpoint. Computer Use Tool transport uses the same-origin /api/chat endpoint, explicitly configured by Add Local AI Providers and validated by Backend before dispatch. The standard provider endpoint and normal chat behavior are not replaced.

## 2026-12-04 — Computer Use model/provider eligibility expansion (SOURCE COMMITTED; VALIDATION PENDING)

Current source changes are on main through the protocol adapter and vision-consent corrections (latest relevant source commits: 864c04e6fbee316e2980aaee84f405f6e62227db and 68f012eaa2afdd55948ab4e4c6be34890fb733f5; protocol/tool adapter implementation commits include af76d612, 90048f5a, 80f8721e, 3f3bbbd4, 53946eb5, 799ff48b and 77ac805c).

Computer Use no longer uses model-name allowlists or requires an exact model-keyed Tool capability declaration before eligibility. Backend adapter resolution is based on Provider type plus configured wire protocol. API Tool transports now include OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent; Local Ollama Chat remains supported. The exact model ID remains bound to Provider/Request/Session and Tool interaction identity. An explicit adapter override is optional but must match the protocol-derived adapter.

A Provider must declare chat or text-generation. Vision-specialty models qualify for Computer Use reasoning only when they also support text generation. API screenshot analysis additionally requires the exact Provider to declare vision or image-input and use one of the typed API Vision protocols. Local Ollama still performs its live capability probe before image-bearing dispatch.

If no exact model-keyed computer_use_tool_capabilities entry exists, discovery uses only the Backend-owned Task Tool Registry as the maximum protocol adapter ceiling. An exact model declaration may narrow the ceiling but cannot expand it; declarations for other model IDs are never reused. The production Registry remains application-only. CU-F Workspace Tools remain excluded, and approval, Action admission, independent verification, and the Launch/Focus Action catalogue are unchanged.

**Important remaining boundary:** Local GGUF and WebView still do not have a reviewed Backend Computer Use Tool transport adapter. Gemma GGUF with mmproj is not made Computer Use eligible by this change; its projector remains an auxiliary Vision sidecar, not a standalone runnable model or Tool adapter.

**Validation:** source and focused regression tests are committed. No Backend pytest, Flutter test/analyzer, live API/Ollama Tool call, live Vision inference, or macOS runtime acceptance has been run on this revision. Do not mark ADR-080/CU-H PASS. Developer-local validation is required after pulling main.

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

## 2026-12-03 — COC-001 T4 active-request outbound probe correction (VALIDATION PENDING)

Current main source corrects the long-lived Fetch/XHR observer so each outbound request is verified against the active probe state, not the first request's captured prompt/Request ID/generation. The observer rechecks active-state identity after asynchronous body inspection; a null Fetch init body falls back to a cloned Request input. Added a multi-turn proof-correlation regression. Exact prompt verification and fail-closed isolation rules are unchanged. Local Flutter validation and authenticated ChatGPT retest have NOT been run on this revision; T4 acceptance remains OPEN. See docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md and docs/history/VALIDATION_LOG.md.

---
## 2026-12-03 — Final ADR-080 Computer Use Task runtime scope (VALIDATION PENDING)

Current `main` baseline: `07c2db4969f78c93d388d2422a414bb702f0f532`.

The canonical Desktop entry point now routes both eligible Local Ollama and API Computer Use through TaskService/TaskRunner. Desktop no longer uses the legacy inference-only Session/Operation creation path for either provider type. It polls `awaiting_computer_use` as a non-terminal state and keeps the exact Request active while the approval/action UI is available.

TaskRunner derives a TaskPostconditionManifest only for exact, supported, simple application directives when explicit postconditions are omitted: launch → `application_running`; focus/observation → `application_focused`. Compound tasks such as launch-and-type are rejected for inference of a weaker success condition. Unsupported or ambiguous targets remain unverifiable.

The production AgentContainer Tool Registry defaults to application-only and explicitly excludes Workspace inspect/read/propose/execute/test Tools. Desktop provider selection requires the exact reviewed adapter ID and exact-model capability declaration for both `observe_application` and `propose_operation`; model-name or generic Vision eligibility is not treated as Tool support. Its trusted consumer composes only `observe_application`; `propose_operation` remains the reserved OperationCoordinator path. CU-F is not enabled. The allowed application Action catalogue remains Launch/Focus only.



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

## 2026-12-03 — T4 ChatGPT post-send route binding update (VALIDATION PENDING)

The live ChatGPT request reached the final fresh-thread generation check and failed with `provider_fresh_thread_generation_mismatch`. The current source was over-constraining ChatGPT's URL to remain at `/` after submission, although the Provider can transition to `/c/{conversation-id}` for the newly-created conversation. The bridge now allows only that bounded ChatGPT route after exact outbound verification and binds the transition to the active Request ID/generation; later route changes remain rejected. Regression source is committed with this change. Local Flutter validation and live retest are pending; T4 acceptance remains OPEN. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`.

---

## 2026-12-03 — COC-001 T4 outbound verification source update (VALIDATION PENDING)

T4 outbound prompt verification now accepts either the existing exact same-origin request-body proof or a narrowly bounded exact visible user-turn proof combined with an observed same-origin POST. Both paths remain bound to the active Request ID and fresh-thread generation. Prompt comparison occurs inside the WebView only; no prompt text or raw payload is logged. Regression source covers the accepted proof-source allowlist. Developer-local Flutter validation and authenticated ChatGPT retest are pending; T4 live acceptance remains OPEN. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — ADR-080 CU-H H0 current-main refresh (BLOCKED)

Refreshed H0 source/readiness review against `main` HEAD `4a479a78084a41afc5f033199bc19f58a70842d3`. CU-C observation Tool registration still awaits trusted Backend target authorization; CU-E latest-main local validation is not established; CU-F Workspace mutation remains disabled; CU-G live API Vision/Ollama/WebView acceptance remains open. The T4 diagnostic source-integrity correction is present, but post-correction Flutter validation remains pending. Current Offline Runtime/XPC and RunnerTests changes require fresh local XCTest. No local tests or macOS/Provider runtime checks were run. **H0 IN PROGRESS/BLOCKED; H1/H2 NOT STARTED; H3/H4 LOCKED; no CU-H/ADR-080 PASS.** See the CU-H runbook and Validation Log.

---

## 2026-12-03 — T4 live rejection diagnostics committed; retest pending

The first authenticated ChatGPT acceptance attempt was blocked by the fresh-thread proof gate (`provider_fresh_thread_contaminated`). Added sanitized, bounded diagnostics to distinguish visible assistant/user matches from composer availability/emptiness without logging prompt or composer text, response data, cookies, tokens or credentials. The public failure reason and fail-closed behavior are unchanged. New redaction/missing-field regression tests are committed; local Flutter retest and live acceptance remain pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-03 — ADR-080 CU-H acceptance contract registered on main (H0 BLOCKED)

Added `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md` on `main` (scope commit `b388b6741b3eb7d4666b8ccd9e017e8c32aa0ec4`). The contract defines sequential H0–H4 gates, local Backend/Flutter/XCTest validation, macOS TCC/AX/ScreenCaptureKit and Provider runtime checks, Full Task E2E, and failure/security/recovery acceptance.

H0 source inspection is recorded against baseline `88f2eb775fbb7de4e90a53a92845469615e00ae9`. The review found that CU-C's `observe_application` Tool is not in the current Provider Tool schema registry; CU-E latest local validation is not established; CU-F's Workspace execution handler remains disabled by its default-false configuration; and CU-G live API/Ollama/WebView acceptance remains open. Developer-local working-tree/toolchain state and macOS/Provider runtime evidence are unavailable in this repository-only execution. **H0 remains IN PROGRESS/BLOCKED; H1/H2 not started; H3/H4 locked. No CU-H or ADR-080 PASS is claimed.** See the CU-H runbook and Validation Log.

---

## 2026-12-03 — Batch 3 private Worker workspace staging source update

The XPC `verifyStage` operation now copies the exact verified App Group wheel inventory into a new private XPC Service TMPDIR workspace. The copy uses descriptor-relative no-follow file operations, bounded 64 KiB reads, source and destination SHA-256 verification, strict regular-file ownership/link-count/mode/size checks, fsync, and a 0600 owner marker containing the exact install request. The workspace contains private `wheels/`, `tmp/`, and `home/` directories. `discardStage` removes only the workspace with the matching owner marker before discarding the App Group stage. Aggregate wheelhouse size is capped at 2 GiB.

RunnerTests source covers exact copy/modes/marker/cleanup, symlink-root rejection, owner-marker mismatch retention and aggregate-size overflow. The prior 63/63 Runner XCTest PASS predates this slice; post-change macOS build/XCTest is pending. No Worker package command is dispatched. Command-sequence enforcement, Runtime output transfer, effective sandbox/network-confinement acceptance and managed Installer integration remain open. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 T4 focused Flutter validation update

T4's focused developer-local Flutter regression suite now passes: **63 tests** across the fresh-thread adapter, WebView bridge and AI WebView manager tests. The two compile errors from the initial test attempt were corrected. `flutter analyze` reported 141 info-level diagnostics; the supplied output contained no warning/error severity diagnostics, but its process exit code was not supplied, so analyzer is not recorded as a clean PASS. Authenticated live WebView acceptance across the five cloud Providers and overall COC-001 acceptance remain OPEN. Details: `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 progress update

T3 Context Projection is source-implemented and its focused developer-local validation is PASS (12 Backend unittest modules, 150 tests; targeted Ruff clean; compileall and `git diff --check` clean). T4 WebView Provider Isolation is now implemented in source on `main`: each of the five supported cloud WebView Providers is navigated to a canonical new-thread route for each Backend Request; an empty-surface proof and exact same-origin outbound prompt-body check are required; response/SSE/DOM/media capture is fenced by Request ID and fresh-thread generation. Unsupported or unprovable states fail closed. T4 Flutter validation, `flutter analyze`, authenticated macOS live WebView acceptance and overall COC-001 acceptance remain pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — Batch 3 Worker fixed-command execution core source committed

Implemented the Worker-side bounded command engine for the three fixed commands in the Diffusers Offline Install plan. The Worker accepts a bounded stdin request, validates its signed XPC Service parent and sandbox entitlements, derives all executable/workspace paths internally, re-verifies staged wheel metadata and SHA-256, and launches only pinned CPython/venv commands without a shell. The command plans create the venv, install only declared local wheels with pip index/dependency resolution disabled, and run pip/import validation. Process execution has a request-wide deadline, cancellation, process-group termination and 256 KiB per-stream output limits. RunnerTests regression source covers command-plan construction and rejection of symlinks, mismatched stage IDs and writable workspaces.

**Integration boundary:** the XPC Service still invokes only `--protocol-version`; no XPC execution method, App Group-to-private-workspace copy, command-sequence state, Runtime output transfer or managed Installer integration is implemented yet. The capability response remains `execution_enabled=false`. No package execution, Registry publication or Runtime activation is enabled.

**Validation:** macOS Xcode build, Runner XCTest, signed Worker execution, cancellation/timeout integration and effective sandbox/network-confinement checks are pending. This is a source implementation record, not a validation PASS. Batch 3 remains PARTIAL/BLOCKED. Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`, and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused Python validation PASS; platform gates remain blocked

Developer-reported macOS validation now confirms the focused three-module unittest suite passes **36/36**, targeted compileall passes, and targeted Ruff reports **All checks passed!** after the latest import-only style commits. The unittest/compileall evidence was collected immediately before those style-only commits; Ruff was rerun afterward on the updated revision. This closes focused Python validation for the affected installer, sandbox and XPC-stage files only. It does not prove effective macOS sandbox/network confinement, native XPC/Worker package execution, successful offline installation, Registry publication/activation, publisher trust review or MPS inference. Batch 3 remains **PARTIAL/BLOCKED**; `execution_enabled=false`, Worker package execution and Registry publication remain disabled. Full commands and evidence: `docs/history/VALIDATION_LOG.md`; remaining acceptance gates: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — Batch 3 staging-path alias regression follow-up (SOURCE + REGRESSION COMMITTED; LOCAL REVALIDATION PENDING)

The developer's latest macOS run reported 33/34 focused tests passing. The remaining test failed before sandbox launch because the lexical staged executable path used `/var/folders` while the validated stage root used its canonical `/private/var/folders` spelling. The validator now enforces containment using the strictly resolved executable while separately rejecting a symlink at the executable's final component. Regression coverage covers a parent-path alias resolving inside staging and final-component symlink rejection. The supplied Seatbelt log contains other optional denials, but they are not established as the cause of this run because validation stopped before process launch.

Post-fix local unittest, Ruff, compileall and effective macOS confinement checks remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection source implementation

Implemented the Backend context projection boundary on main. MemoryContextProjection now selects context by persisted MemoryOwnerScope: only response-only CHAT/QUESTION turns in Conversation scope receive the bounded transcript from the exact ConversationStore ID; TASK/PROJECT intents do not inherit Chat history; Project scope resolves only the exact ProjectContext; Conversation/Ephemeral execution metadata is transient. RequestWorker forwards the persisted typed owner to ExecutionEngine, which rejects owner/project/persistence mismatches. The projected provider prompt remains transient and separate from the original Request prompt, routing/capability selection, event metadata and response envelope. Response-only single/multi-Provider paths share the same owner scope; Project telemetry cannot fall back to a global default Project.

Source and regression details: docs/history/COC-001_T3_CONTEXT_PROJECTION.md. Developer-local unittest, Ruff, compileall and diff-check are PENDING; no T3 validation PASS is claimed. T2 remains locally validated. Next gate: run the exact T3 commands in docs/history/COC-001_T3_CONTEXT_PROJECTION.md. T4 WebView fresh-thread isolation remains separate.

---

## 2026-12-03 — Batch 3 Seatbelt Homebrew executable-path follow-up (EXACT-PATH FIX COMMITTED; LOCAL REVALIDATION PENDING)

The developer's latest macOS run passed 33/34 focused unittest cases; the sole failure remains the Seatbelt host/staging Python venv bootstrap. The supplied Seatbelt log identifies metadata denial on Homebrew's intermediate formula-level `bin/python` symlink. A narrowly scoped source/test correction now allows that exact path only after it resolves to the already verified base executable, and the interpreter-only smoke test uses `-S --without-pip` to avoid unrelated ensurepip/global-site initialization. The pre-fix Ruff I001 import-order issue was corrected on main; compileall passed. Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`. Post-fix local unittest, Ruff and compileall are pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — ADR-080 CU-G live acceptance package and vision-boundary documentation sync

Added `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` with bounded positive/negative runtime checks for exact API Vision disclosure, Local Ollama live probe and dispatch authorization, and WebView's text-only/no-hidden-Tool boundary. Synchronized the normative Computer Use Session Contract, Computer Use architecture overview, ADR-080 status, and System Architecture / Ordinary Chat attachment boundary wording. Focused local validation remains PASS (31 tests, Ruff clean, compileall clean); live API/Ollama/WebView acceptance remains OPEN and must be performed on the configured macOS runtime. No Provider capability, consent, Tool, Action or Workspace authority was expanded.

---

## 2026-12-03 — COC-001 T2 focused validation completed

COC-001 T2 Owner Scope Admission source implementation and its scoped local validation are complete. Developer-reported macOS evidence: six focused Backend unittest modules passed (89/89); targeted Ruff passed; `python -m compileall -q agent api tests` completed without errors. This closes T2's scoped validation gate only; it is not full Backend, Flutter/Desktop, live WebView or overall COC-001 acceptance. T3 — Context Projection Enforcement — is next. Detailed evidence: docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-03 — Batch 3 Homebrew executable resolution follow-up (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Homebrew resolver now derives its Cellar formula from the resolved base executable, validates the resolved base prefix against the exact formula version, and admits only the exact opt/bin alias resolving to that executable. The regression fixture now includes the formula-level bin symlink used by Homebrew. Commits: source `e1cd5d84a6945291336e5037b7bea0f43f54d2fc`; test `e90d6af5f004bd5847f1f2868ae70cd2c3d74b2a`. Local macOS unittest, Ruff and compileall have not been run; the Seatbelt host/staging Python integration test remains pending. Batch 3 remains PARTIAL/BLOCKED; no execution or Registry publication gate is opened.

## 2026-12-03 — ADR-080 CU-G focused validation PASS after Ollama pre-authorization regression correction

Developer-reported local macOS validation from the Backend virtual environment: the four-module CU-G pytest selection completed with **31 passed, 1 warning, 22 subtests passed** in 0.26s; targeted Ruff over all eight CU-G source/test files reported **All checks passed!**; targeted compileall over the same eight files completed without errors. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias.

The regression correction in commit `36d5429085d513b9422f68ad05092e1cbce21120` now asserts that no HTTP client is constructed when the required pre-image-send authorization callback is absent. This matches the existing production fail-fast behavior; no production authorization boundary was changed. Focused CU-G pytest/Ruff/compile validation is PASS. Live API/Ollama/WebView runtime acceptance remains open; this is not a full Backend or E2E validation.

## 2026-12-03 — COC-001 T2 feedback recovery and Ruff corrections (HISTORICAL; VALIDATION LATER PASSED)

Extended the corrective batch after reviewing the developer's exact 89-test/Ruff output. Feedback-ledger validation now rejects custom event/payload mappings as malformed ledger data while allowing feedback dictionary subclasses to reach the intended validation/projection fail-closed boundaries. Recovery inspects dictionary-subclass Request snapshots inside its guarded per-candidate path; regression fixtures now include the required approval digest and Session revision, and isolate terminalization-adapter failure from feedback-schema validation. The capability-failure test now mocks the decomposer method correctly. Ruff findings addressed in the reported scope: three justified broad-exception suppressions at fail-closed boundaries, `RuntimeError` → `TypeError` for a non-callable admission capability, import ordering, and two combined context-manager statements. Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`. No owner-scope contract or Action execution boundary changed. At the time of this corrective batch, the final local rerun was still pending. The subsequent developer-reported 89-test/Ruff/compileall PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

## 2026-12-03 — ADR-080 CU-G Local Ollama bounded response streaming (SOURCE + REGRESSION COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Hardened `backend/agent/inference/ollama_inference.py`: both `/api/show` capability-probe responses and `/api/generate` inference responses are consumed through HTTPX streaming and rejected above 8 MiB before full-body buffering. Added regression coverage for oversized inference output and oversized capability-probe output; the latter asserts the pre-image-send authorization callback is not reached. Provider capability policy, endpoint restrictions, authorization ordering and execution authority are unchanged. Commits: source `f748863c799e9277f6351770800f53d1ec2537da`; tests `2e1c085850858445aab085dfe6ae278bf9585ded`, `7ea2e3d04dfa7b6ab7a4457d11e665abd5ba0cc0`, `670cb314d89d11601c1140f3e6dbda2ffdfd8c36`. Developer-reported focused validation passed: four-module pytest 31 passed / 1 warning / 22 subtests, targeted Ruff over eight CU-G files clean, and targeted compileall over the same files clean. The warning is the non-failing AnyIO/PytestRemovedIn10Warning. CU-G live API/Ollama/WebView acceptance remains open.

## 2026-12-03 — COC-001 T2 feedback recovery corrective source fixes (HISTORICAL; VALIDATION LATER PASSED)

Corrected two confirmed issues on `main`: the live feedback-resume path now classifies a non-canonical event-ledger container as `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID` (rather than an entry-read failure), and the capability-failure regression now installs an explicit `Mock` for the decomposer method before configuring its exception. Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`. No COC-001 owner-scope semantics or Action execution boundaries changed. At the time of this corrective-source entry, local validation had not yet been rerun. The subsequent developer-reported focused validation PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md.

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 fix and focused validation PASS

On `main`, commit `4b75ad4c88d446e54ec8382286d2a689a1154bf1` combines the API Vision HTTP client and stream context managers, resolving Ruff SIM117 without an intended protocol or execution-authority change. Developer-reported local validation: targeted Ruff passed; the four-module CU-G pytest selection passed (30 tests, 22 subtests, one AnyIO/Pytest deprecation warning); targeted compileall passed. Focused CU-G validation is PASS; live API/Ollama/WebView runtime acceptance remains open. Full evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Batch 3 macOS sandbox regression follow-up (SOURCE FIX COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused validation: 33 unittest cases ran; 32 passed and the macOS Seatbelt venv bootstrap test failed with "Operation not permitted" for Homebrew's /opt/homebrew/opt/python@3.14/bin/python3.14 alias. Ruff reported five findings in the XPC stage adapter; compileall completed successfully. Corrective source/test commit: fce11e9bee21640cf2738e417b7dce6ce3bb4bcd. It corrects Homebrew Cellar-to-opt alias resolution, closes the captured stderr pipe after draining, and fixes the reported Ruff findings with a regression for the alias layout. Post-fix local unittest, Ruff and compileall have NOT yet been run. Batch 3 remains PARTIAL/BLOCKED; no sandbox acceptance or execution enablement is claimed.

## 2026-12-03 — ADR-080 CU-G API Vision response bound (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Hardened `backend/agent/inference/api_vision.py` to stream Provider responses and reject decoded bodies above 8 MiB. Added an oversized-response regression. Provider/model allowlists, endpoint policy and execution authority are unchanged. Local validation is pending; no PASS is claimed. CU-G live API/Ollama/WebView evidence remains open.

## 2026-12-03 — COC-001 T2 Owner Scope Admission implemented in source (HISTORICAL; LOCAL VALIDATION LATER PASSED)

Canonical `MemoryOwnerScope` now models Conversation, Project and Ephemeral as mutually exclusive Request owners and is persisted in Request state. Task API validates Conversation/Project identity and resolves unscoped Tasks to Ephemeral; Provider Panel cloud sends are explicitly Ephemeral and no longer use the default Project ID. TaskRunner carries the exact owner through deferred execution and Project Resume Build; RequestWorker uses durable ProjectContext only for the exact Project owner and otherwise passes no Project ID with persistence disabled. Focused regression source was added/updated.

Evidence and exact local validation commands: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`. Source is committed on `main`; local Backend tests, Ruff and compileall are pending and no PASS is claimed. Existing Conversation/Project data is preserved. Next: run T2 local validation, then T3 context projection.

## 2026-12-03 — Batch 3 Managed Offline Runtime Installer scope locked

The remaining Batch 3 implementation boundary and exclusions are recorded in `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`. Next implementation slice: fixed Worker command dispatch and execution lifecycle, followed by bounded Runtime output transfer and integration into the existing managed Installer. Implementation/review/tests/docs are owned on `main`; target-Mac Xcode/XCTest, effective sandbox/network-confinement and real-install evidence remain developer-local acceptance gates. Worker execution and Registry publication remain fail-closed until those gates pass. This is scope registration only, not a Batch 3 completion or validation claim.

## 2026-12-03 — COC-001 T1 Scope Audit COMPLETE; T2 next

T1 source audit is complete on main. Confirmed findings: Provider Panel cloud sends omit owner identity and Backend submits them with project_id="default"; RequestState lacks canonical Project/Ephemeral owner scope; Task API accepts Conversation ID but not Project ID; dedicated MyAgentWorkspace Resume Build is Project-ID scoped; WebView generic sends reuse the registered Provider page/thread and request capture generation does not isolate remote thread context. Full evidence and source call graphs: `docs/history/COC-001_SCOPE_AUDIT.md`.

This was a read-only source audit and documentation update. No application source code changed, no local tests or live WebView acceptance were run, and no validation PASS is claimed. Existing Conversation/Project data remains untouched. Next package: COC-001/T2.


## 2026-12-03 — ADR-080 CU-G Provider Capability Matrix (SOURCE + FOCUSED VALIDATION COMPLETE; LIVE RUNTIME EVIDENCE OPEN)

The canonical Computer Use Provider capability matrix is implemented at `backend/agent/provider_capability_matrix.py`. Tool capability is constrained by Provider class and exact reviewed adapter pair: API supports the reviewed OpenAI Chat Completions and explicitly configured Ollama Chat pairs; Local supports only Ollama Chat; WebView and Custom expose no Tool adapter. API Vision uses the exact protocol/model allowlist; Local Ollama Vision is live-probe-only with pre-image-send authorization; Local GGUF and WebView remain text-only. The API Vision service and trusted Tool profile resolver consume the matrix. Provider self-claims cannot expand support; no fallback, Action authorization or Workspace execution authority is added.

Developer-reported local macOS validation: four focused test modules **29 passed, 1 warning, 22 subtests passed**; targeted `ruff check` over eight files clean; `python -m compileall -q agent tests` clean. Formatting was explicitly waived and is not an acceptance gate. Real API/Ollama/WebView runtime evidence remains open. CU-H/E2E is separate. The authoritative CU-G completion boundary and gates are in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Managed CPython launch readiness preflight (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

Worker readiness now launches only the fixed app-bundled `python3.14 --version` process and requires normal exit plus exact bounded CPython 3.14.10 output. Arguments, environment and working directory are fixed; the process has a one-second deadline and SIGTERM/SIGKILL escalation. No wheel or package code is executed. Regression source covers version drift, trailing output and oversized output. Commits: `481c169307f54330b07e3bb2bb67156a77f46e2f`, `facea52f062dbdfb580eb21d09a42296175864f5`, `eb7152c5c51f9850ee1cdf1f2764c540f8542db4`, `d0754c2739ef389dcc0b5d08284048d2aca49f69`, `1b857c93ccbdf639acdd3fc70b652070842ef440`, `13ede4c2aeec893157e8a16a5a41af4b359a52e4`. Source-equivalent Swift 6.2.1 Linux launch/version/timeout smoke passed. Actual Worker/Runner target type-check, XCTest and macOS sandbox validation remain pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Managed CPython ARM64 preflight hardening (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

Worker readiness now requires the bundled CPython executable and `libpython3.14.dylib` to have 64-bit little-endian ARM64 Mach-O headers, checked with bounded no-follow reads and without executing the binaries. Added regressions for wrong CPU type in either file. Source/test commits: `d9a1ca622be1056bb6d660cddf033675202fea34`, `a01d26591932c42160ccb4335fe44f64876feb7a`. A standalone Swift 6.2.1 Linux source-equivalent helper smoke passed valid ARM64, wrong CPU and symlink cases. Actual Worker target type-check, Runner XCTest and macOS/Xcode validation remain pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03 — Worker readiness requires pinned managed CPython (SOURCE + REGRESSION; FULL VALIDATION PENDING)

The Worker probe now validates the fixed app-bundled CPython 3.14.10 runtime layout and exact bounded provenance via no-follow file access. Missing or drifted provenance and symlinked runtime paths fail readiness. Commits: `0eb47585511d12ae369bca809700f49bba19133d`, `edbb010ed84e077388a1d18137fde2fc5ee57475`, `516c7f63859ac473c2ad844111527d5241f21249`, `c7d0539d6f12718e6c3a94407276247a80d07bb9`, `a920ca4fb9645804b169a277de620a6f2740daf4`, `0753b13c5882fd34e24d887394bd07a26daff8b2`. Standalone Swift helper smoke passed; full macOS/XCTest/XPC validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — CU-F per-syscall guard regression correction (SOURCE COMMITTED; POST-FIX LOCAL VALIDATION PENDING)

Corrected the initial Request mutation admission call to pass the ProcessManager instance required by the static guard helper. This was the root cause of callback admission failing with TypeError, which also prevented the partial Action-batch regression from creating its first directory. Bound loop-local descriptor/component and write-chunk values in filesystem syscall callbacks to satisfy Ruff B023 without changing syscall ordering. Invalid mutation-context manager types now raise TypeError; cancellation race tests catch the expected RuntimeError rather than a blind Exception.

Source commits: 8b000fc71ded0705d4b1afbd0f8098e387813442, 939172fcaec56b3ce589ad122c1ceab8e3f8349b, c962d69cce750a22a1104b70948b1259b12a7cfc, 3e1b09d68af38a49e6f38d80733a838f9316da98. Test cleanup commit: 3593630145df2a94df8af78733fce4d72964a7a2.

Developer's pre-fix local run: 73 tests with 3 failures and 2 errors; Ruff reported 7 findings (3 B023, 2 TRY004, 2 BLE001); compileall passed. Post-fix local unittest/Ruff/compileall have not yet been run. No PASS is claimed. Production Workspace mutation remains disabled; in-flight OS syscalls are not forcibly interrupted.
## 2026-12-03 — ADR-080 CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION; VALIDATION PENDING)

The Workspace mutation callback no longer holds the global ProcessManager cancellation lock for its full duration. ProcessManager.run_current_mutation_step now performs Request tombstone/deadline admission and invokes one filesystem mutation/durability syscall under the cancellation lock. This permits cancellation between syscalls and rejects later side effects while preserving atomic admission of each individual syscall. Regressions cover cancellation between steps, cancellation racing an admitted syscall, and deadline expiry after Action admission. Local unittest, Ruff and compileall validation are pending. In-flight syscalls are not forcibly interrupted; production Workspace mutation remains disabled.

## 2026-12-03 — Strict Worker wheel descriptor schema (SOURCE + REGRESSION; FULL VALIDATION PENDING)

The Worker v1 request decoder now rejects unknown/missing nested wheel descriptor keys and non-object entries. Commits: `ca92226fd5d89cd0250df4390faf8370715f55ec`, `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift schema smoke passed; full Runner XCTest/macOS validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — XPC wheel-transfer deadline and basename hardening (FULL VALIDATION PENDING)

Corrected literal `.whl` basename matching and aligned the helper subprocess deadline with the request timeout. Added regressions for cancellation after a partial multi-chunk copy and request-specific timeout. Commits: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`, `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Standalone regex smoke check passed; compile/unittest/Ruff remain pending. Adapter still is not connected to the managed Installer transaction. Worker package execution, output transfer, confinement and Registry publication remain gated; `execution_enabled=false`. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Diffusers offline XPC transfer cancellation source (LOCAL VALIDATION PENDING)

The Backend wheel-transfer adapter now checks cancellation during wheel hashing/copying and helper execution. The signed helper runs in a dedicated process group with SIGTERM/SIGKILL termination; cancellation attempts remote owned-stage discard and local transfer-stage cleanup. Added regressions for copy-time and helper-time cancellation. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; regression commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

No local compile, unittest or Ruff validation was executed in this environment. The staging adapter remains unconnected to the managed installer transaction. XPC package execution, output transfer, confinement validation and Registry publication remain gated; `execution_enabled=false`. Batch 3 remains PARTIAL/BLOCKED.

Next: run local Python compile/unittest/Ruff validation, then continue with the bounded Worker execution and validated Runtime output-transfer slice on the macOS host.

## 2026-12-03 — macOS Runner XCTest suite PASS (63/63; EXECUTION STILL DISABLED)

Developer-reported local Debug XCTest validation for the `Runner` scheme completed with `** TEST SUCCEEDED **`. The `RunnerTests` suite executed 63 tests with 0 failures and 0 unexpected failures. This closes the focused Runner XCTest gate only.

No stage transaction, chunk transfer, stage verification/discard, bounded output transfer, sandbox confinement/network denial, cancellation/timeout or package execution is validated by this result. The previously confirmed signed Worker and live capability probe remain read-only. No sandbox, signing, Team-ID, peer-authentication or execution policy was weakened. `execution_enabled=false` remains mandatory; package execution and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

Next: validate the actual bounded XPC stage/transfer lifecycle and output path on the developer's macOS host, followed by confinement and cancellation/timeout negative tests.

## 2026-12-03 — Embedded Worker signature and live XPC capability verification PASS (EXECUTION STILL DISABLED)

Developer-reported local macOS evidence after `git pull origin main`, `flutter clean`, and `flutter build macos --debug`: the embedded Worker at `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker` reports signing Identifier `dev.miladshz.myagent.OfflineRuntimeWorker`, Team ID `J2NACNR7GZ`, and passes `codesign --verify --strict --verbose=4` (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The XPC Service reports Identifier `dev.miladshz.myagent.OfflineRuntimeService`, the same Team ID, and its strict signature verification also passes.

The Runner-hosted `--offline-runtime-capabilities` probe completed with exit 0 and returned `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_verified_execution_disabled","worker_ready":true}`. This confirms the live Runner-to-Service capability request and exact Worker signature verification. It does NOT validate stage preparation, chunk transfer, stage verification/discard, output transfer, confinement, cancellation/timeout, or package execution. `staging_available=true` is capability metadata, not evidence that a staging transaction has passed.

No sandbox, Team-ID, peer-signing, or execution policy was weakened. `execution_enabled=false` remains mandatory; package execution and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED. Next: inspect the available Xcode test scheme and run the relevant macOS XCTest suite on the developer Mac, then proceed to separately bounded stage/transfer integration validation.

## 2026-12-03 — Worker code-sign identifier override validated; persistent Xcode setting committed (LOCAL TARGET BUILD PASS; EMBEDDED APP VALIDATION PENDING)

Developer ran a direct Debug build of the `OfflineRuntimeWorker` target with `OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker"`. Xcode's verbose log showed the actual `codesign` invocation included the explicit `--identifier dev.miladshz.myagent.OfflineRuntimeWorker` argument. The target build succeeded; `codesign -dv --verbose=4` reported the exact fully-qualified identifier and Team ID `J2NACNR7GZ`; `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`. This isolates the defect: `CODE_SIGNING_IDENTIFIER` alone was not forwarded to `codesign`, while `OTHER_CODE_SIGN_FLAGS` is.

Persisted the proven flag in both Debug and Release configurations of the Worker target as `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"`, without changing the verifier, Team-bound checks, entitlements, App Sandbox, or execution policy. Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`.

The direct target build is validated on the developer's Mac. The persistent project setting has NOT yet been validated by a fresh build without command-line overrides, nor by inspecting the Worker after embedding in the Runner/XPC bundle. Next: pull this commit, perform a clean Debug Runner build, inspect the embedded Worker identifier and strict signature, then rerun the read-only capability probe. XCTest, stage/transfer, output transfer, confinement, cancellation/timeout and package execution remain unvalidated. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication gates remain closed.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.


## 2026-12-03 — CU-F implementation follow-up (LOCAL VALIDATION PENDING)

Fixed the Workspace approval card's Action-name field to match the canonical Backend envelope and added a regression fixture using that contract. Added a fail-closed packaged-runtime fence: a frozen PyInstaller Backend does not advertise/register `run_workspace_tests` unless a trusted absolute Python interpreter is injected; `sys.executable` is not treated as Python in a frozen app. Local Ruff, focused Backend tests and Desktop Flutter checks are pending. CU-F remains in progress; production Workspace mutation execution remains gated.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — CU-F Workspace Operation recovery isolation: focused local validation PASS

Developer-reported local evidence on the latest recovery-isolation source: targeted Ruff check for `agent/computer_use/workspace_operation_store.py` and `tests/test_computer_use_workspace_operation_store.py` returned `All checks passed!`; `python -m unittest tests.test_computer_use_workspace_operation_store` completed 29 tests with `OK`. This validates only the named lint and focused unittest scope. Full backend validation, Desktop/E2E validation and production Workspace mutation/test execution are not implied; CU-F remains in progress and production execution gates remain closed.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — Add safe XPC capability failure classification (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

After the Worker path correction was pulled, the Runner-hosted capability probe still returned the fixed generic failure and exit 68. The diagnostic previously discarded the typed client error. It now emits only a stable allowlisted classification (for example `connection_interrupted`, `connection_invalidated`, `connection_timed_out`, `invalid_response`, `signing_identity_unavailable`, or `remote_object_failure`); arbitrary NSError text, paths, and other potentially sensitive details are not logged. The XPC remote-object error handler is distinguished from ordinary connection invalidation. Added XCTest coverage for every stable code and unknown-error fallback.

Commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed` (typed error classification), `fb54a267fc350400cbef98b8cd559f327b23ce17` (Runner diagnostic output), `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678` (regression test). The user's latest run after the Worker-path correction still reported generic exit 68; no successful handshake is established. Local validation of this diagnostic improvement is pending. Batch 3 remains PARTIAL/BLOCKED; execution remains disabled.

---

## 2026-12-03 — Align XPC Worker lookup with embedded bundle layout (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Developer inspection of the Debug app bundle showed the XPC Service launches and the Worker is embedded at `Contents/MacOS/OfflineRuntimeWorker`, while the Service verifier incorrectly searched `Contents/Executables/OfflineRuntimeWorker`. The canonical fixed path is now defined in the shared Worker protocol and consumed by the Service verifier/runtime probe; the verifier checks the real `Contents/MacOS` directory and still performs strict file-type, executable-bit, code-signature, Team ID and entitlement validation. Added an XCTest asserting the canonical bundle path components.

Source commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40` (shared path), `e94c08442a4d769ddb74cc49a3960ff439e4104a` (Service verifier), `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e` (regression test). Developer-reported read-only inspection also confirmed Runner/Service expected and actual Team IDs both equal `J2NACNR7GZ`, and the Service process appeared in unified logs. No post-change build, XCTest or successful capability handshake is claimed. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

---

## 2026-12-03 — XPC diagnostic bypasses Flutter/backend startup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner's exact `--offline-runtime-capabilities` invocation now branches before `FlutterAppDelegate.applicationDidFinishLaunching`. Normal launches still call the superclass unchanged; the diagnostic launch stays in the sandboxed Runner process and calls only the bounded read-only XPC `getCapabilities()` path. This prevents unrelated Flutter/Debug backend authentication startup from blocking the XPC probe. Source commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. No local build, XCTest rerun, or live XPC handshake is claimed. Debug local-client authentication remains required for normal Debug Desktop/backend operation. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; no stage, wheel transfer, package execution or Registry publication.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression (TEST SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `test_recovery_continues_after_one_candidate_persistence_failure` to prove that a per-record persistence exception does not abort recovery of other expired claims. The failed candidate remains recoverable on a later sweep; independently persisted claims become `outcome_unknown`; no replay is permitted. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local unittest/Ruff/format/compile validation is pending. Production Workspace mutation and test execution gates remain closed.

---

## 2026-12-03 — CU-F Workspace Operation recovery sweep isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Workspace Operation startup recovery now isolates failures to individual persisted records. A malformed, unreadable or unpersistable candidate remains untouched and is not assigned an inferred terminal outcome; independent expired leases continue to transition to non-replayable `outcome_unknown`. Recovery diagnostics contain only a canonical Operation ID when the filename validates and the exception type. Process-control `BaseException` values propagate.

Source commit: `596ef9c45c449e28248ae8b8032fc885a7dc622b`. Regression commit: `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local unittest/Ruff/compile/format validation has not run. CU-F remains in progress and production Workspace mutation/test execution gates remain unchanged.

---

## 2026-12-02 — Read-only XPC capability diagnostic entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the fixed `--capabilities` command to the separately signed `Contents/MacOS/OfflineRuntimeClient` helper. It makes only the existing bounded `getCapabilities()` XPC call, emits a bounded five-field JSON diagnostic, and performs no stage creation, wheel transfer, package execution or Registry mutation. Unknown two-argument commands remain rejected; existing transfer/discard commands are unchanged. Added a Runner XCTest for the diagnostic schema and the invariant `execution_enabled=false`.

Source commits: XPC diagnostic serializer `894fc2586143124cc8816408863d7d580f93e4f5`; helper command `fcc06209ebbbd13dbab5af41db2881f79082b3af`; regression test `7e0d034a1046107afa11eada472d97713323135c`.

Next local acceptance: pull main and perform one Debug build/test, then run `Contents/MacOS/OfflineRuntimeClient --capabilities` from the signed app bundle. This is the first live XPC handshake attempt. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

---

## 2026-12-02 — Worker signing no longer injects Debug base entitlements (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Worker Debug and Release target configurations now set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO`. The developer's signed Worker contained `com.apple.security.get-task-allow = true`, while the source entitlement file declares only App Sandbox and inheritance and the existing signing-metadata policy permits `get-task-allow` only when absent or false. Xcode's effective Worker build setting showed `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = YES`; this targeted change prevents Xcode from adding that base entitlement without weakening the sandbox or changing Team signing. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

Next local validation: rebuild once, inspect Worker effective build settings and signed entitlements, verify strict nested signatures, then run the read-only capability handshake only if the Worker metadata passes. The previous user-reported bundle had valid nested signatures and correct XPC embedding, but its Worker entitlement was rejected by the source policy. No post-change validation is claimed. `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — XPC embed destination path made explicit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner `Embed XPC Services` PBXCopyFilesBuildPhase previously selected destination subfolder 16 (XPC Services) but left `dstPath` empty. It now explicitly sets `$(CONTENTS_FOLDER_PATH)/XPCServices`, matching a known macOS XPC embedding project configuration. The earlier product file-type correction (`wrapper.xpc-service`) remains in place. Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.

Developer-reported Debug build still omitted the XPC service; the supplied grep over its build log found no XPC copy-phase command. The new destination correction has NOT been built or validated locally. Next: pull main, perform one Debug build, verify the service and Worker at their final bundle paths, then inspect nested signatures/effective entitlements and perform the read-only capability handshake. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

---

## 2026-12-02 — CU-F filesystem syscall boundedness increment (SOURCE COMMITTED; VALIDATION PENDING)

The Workspace filesystem boundary now enforces a 1 MiB UTF-8 publication ceiling and limits each os.write call to 65,536 bytes, with Request deadline checkpoints between writes and before file/directory fsync. move_file now requires atomic no-replace rename semantics through Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL); no check-then-rename fallback remains. Unsupported platforms, missing native symbols and filesystems rejecting the exclusive primitive fail closed.

Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed. Regression commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.

Local unittest/Ruff and native macOS/Linux validation have NOT RUN; no PASS is claimed. In-flight syscalls including fsync are not forcibly interrupted. Production execute_workspace_action remains disabled. Detailed contract and limitations are recorded in ADR-080 and docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-02 — XPC service product file type aligned (LOCAL VALIDATION PENDING)

Changed the Runner project's `OfflineRuntimeService.xpc` product reference from the generic `wrapper.xpc` file type to the Xcode XPC-service product type `wrapper.xpc-service`. The local Xcode project inspection supplied by the developer showed Xcode's normalized product reference uses `wrapper.xpc-service`, while `main` still declared `wrapper.xpc`. The Runner target dependency and `Embed XPC Services` copy phase were already present; this correction aligns the embedded product reference with the actual `com.apple.product-type.xpc-service` target. Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.

Local Xcode rebuild, confirmation that `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc` exists, nested signature/entitlement verification and live XPC handshake are pending. This is a targeted source correction, not proof that the embedding issue is resolved. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

## 2026-12-02 — CU-F Partial Effect regression validated (USER-RUN)

The developer pulled `origin/main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` and ran the six focused unittest modules: **72 tests, OK**. This includes the new two-Action Partial Effect / durable UNKNOWN / no-replay regression. Targeted Ruff over four files, including the modified Workspace handler test, returned **All checks passed!**. Runtime Extension and Managed Runtime messages were logs; unittest had no failures/errors. This closes the pending local-validation item for this regression only. Evidence does not establish full-backend lint, Desktop/Flutter, E2E, or production acceptance. Next CU-F work: platform syscall boundedness/semantics and Desktop approval-surface validation. Production Workspace mutation remains closed.

## 2026-12-02 — CU-F partial Action-batch effect regression added (VALIDATION PENDING)

Added a handler-level regression for an approved two-Action Workspace batch: the first Action creates a directory; the second Action fails. The test asserts the partial filesystem effect remains, the second file is absent, the durable Workspace Operation is still `outcome_unknown` after reopening the store, and the same Tool call cannot replay the batch. Commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.

The prior developer-local six-module unittest PASS (71 tests) and targeted three-file Ruff PASS were run before this regression was added. Re-run the six-module suite and expand targeted Ruff to include the modified Workspace handler test. No PASS is claimed for the new regression yet. Production Workspace mutation dispatch remains closed. Next CU-F work: platform-specific filesystem syscall boundedness/semantics audit and Desktop approval-surface validation.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS on latest main

Developer-local validation was rerun after pulling the latest `main` (including formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`). The six-module unittest command covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions, and both lifespan modules completed **71 tests: OK**. The targeted Ruff command over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, and `tests/test_computer_use_provider_tool_definitions.py` returned **All checks passed!**. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

This closes the pending post-formatting local regression and targeted-lint recheck. Evidence is developer-reported local output, not independently executed by the agent. Scope is limited to the named six unittest modules and three Ruff files; it is not full-backend lint, Desktop/Flutter, E2E, or production acceptance. Production Workspace Action execution remains gated. Next CU-F work remains the documented partial-effect/UNKNOWN persistence audit and tests, filesystem syscall boundedness/semantics review, and remaining Desktop approval-surface validation.

## 2026-12-02 — CU-F six-module regression PASS; final Ruff import spacing fix committed (REVALIDATION PENDING)

Developer-local six-module unittest run: **71 tests, OK**. The subsequent targeted Ruff command reported one remaining I001 in `backend/tests/test_computer_use_workspace_operation_store.py`. Inspection identified an excess blank line at the import/module boundary; corrected as a formatting-only change in commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`. The 71-test result predates this whitespace-only commit. Ruff and the six-module suite must be rerun against the latest main; no post-fix Ruff PASS is claimed. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression failure and correction (REVALIDATION PENDING)

Developer-local six-module unittest run: 71 tests, 2 failures (69 passed). Fixed the Store's permissive `*_test.py` acceptance so it matches the trusted handler's canonical `test_*.py` rule, and refreshed the Provider Tool Registry test's expected names to include the registered fixed-profile `run_workspace_tests`. Commits: `7253767754927c4dd145f23c165d4a8eb6ff4664`, `9459e363c9c796a08bffb03e3d05b8f05a33a22e`. Post-fix local validation pending. Evidence: `docs/history/VALIDATION_LOG.md`; current phase: `docs/roadmap/CURRENT_PHASE.md`. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

The developer pulled `origin/main` through `ffea0a2779494604b3db2a1bece28281c5733bdf` and reran targeted Ruff over the seven CU-F source/test files from `backend/`; result: `All checks passed!`. This is a focused Ruff PASS only. The previously reported 37/37 focused unittest result predates the final import-order-only edits and was not rerun by this command. Full backend lint, Flutter/Desktop validation and E2E are not claimed. Production Workspace mutation dispatch remains gated pending remaining CU-F acceptance work. Evidence: `docs/history/VALIDATION_LOG.md`; current status: `docs/roadmap/CURRENT_PHASE.md`.

Import-order follow-up: final inspection of Ruff's suggested grouping showed the test's `agent.filesystem` import belongs after `agent.core.request_state`; this ordering was corrected in `ff04da3fa057a6a48a49e3fc22e8835710bbaaee`. Ruff has not yet been rerun on the final tree.

## 2026-12-02 — CU-F focused unittest PASS; final import-order lint cleanup pending recheck

Developer-local evidence on the UTC-corrected `main` revision: `test_computer_use_workspace_tool_handlers.py` passed 16/16 and `test_process_manager.py` passed 21/21 (37/37 total). The targeted Ruff command over the seven CU-F files then reported exactly three fixable `I001` import-order findings: WorkspaceToolHandlers, ProcessManager and its Workspace handler test module. No runtime or behavioral test failures were reported in this run.

Applied import-order-only corrections directly on `main` (no behavior changes): `f6b4f9b00a54bf822b36d7ba3969a5661065bb7f` (Workspace handler), `76ae66067ad204599c95ba5281fd5d4715175df1` (ProcessManager), and `88c3ea68f335f8bbb689a024a396d1d52283a487` (Workspace handler tests). The 37/37 test result is developer-reported evidence on the immediately preceding UTC-corrected revision; tests have not been rerun after these import-only edits. Targeted Ruff recheck is pending, so lint is not yet marked PASS. CU-F remains in progress and production Workspace mutation execution remains gated.

## 2026-12-02 — CU-F UTC alias regression correction (USER-REPORTED FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

The developer reran the two focused unittest modules after the Ruff cleanup. The Workspace handler module ran 16 tests and failed 4 with NameError: `timezone` remained at three runtime call sites after its import was replaced by `UTC`, and the test module referenced `UTC` without importing it. The ProcessManager module ran 21 tests and failed 3 because terminal evidence timestamping still referenced `timezone.utc` after the import cleanup. These failures are import-alias regressions; no behavior-level assertion failure was reported.

Corrected all remaining UTC references to use the imported `datetime.UTC` alias consistently, including the Workspace test fixture. Source commits on `main`: `2c8ca9bdeae397e30459b9c92f868cf566447c4d` (Workspace handler), `b3fb8b3375c7cf2eb7f43b519bb775b416e9d603` (ProcessManager), and `a2ee15e48f1448870d88b9cf1e4258b54acc9920` (Workspace tests).

The supplied local evidence is FAIL (16 tests: 4 errors; 21 tests: 3 errors). Post-fix unittest and targeted Ruff validation have NOT RUN; no PASS is claimed. Next step is to pull `main` and rerun both focused unittest modules and targeted Ruff. Production Workspace mutation execution remains gated.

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

The five approved filesystem Actions now receive a trusted Request mutation context with the earlier Session/execution-lease deadline. ActionExecutor dispatches them through ProcessManager's cancellation-serialized guard, and FileSystemManager checks deadline before each mutation syscall boundary. Cancellation that wins admission prevents Action entry; cancellation cannot be latched through ProcessManager while the guarded callback runs. Deadline expiry blocks subsequent side effects. An in-flight OS syscall cannot be forcibly interrupted; ambiguous outcomes remain UNKNOWN. Production execute_workspace_action remains disabled. Local tests, Ruff and compileall were not run; no PASS is claimed. See ADR-080, COMPUTER_USE_SESSION_CONTRACT.md, CURRENT_PHASE.md and VALIDATION_LOG.md.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group for Personal Team signing (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The macOS XPC staging group now uses `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime`, derived from the effective Team ID. Runner, service and helper validate the same ten-character Team identity before resolving the container. macOS does not require registration/provisioning for this team-prefixed App Group form. Team-bound XPC checks and App Sandbox remain enabled; ad-hoc signing remains excluded from this profile. Local Xcode signing, entitlement expansion, container resolution and live XPC validation are pending. `execution_enabled=false` remains invariant. See ADR-132 and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — ADR-080 CU-F cancellation-serialized mutation guard foundation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Added ProcessManager.run_with_request_mutation_guard to serialize one bounded mutation callback with cancellation latching and reject expired deadlines before callback entry. Added regression source for cancelled/expired admission and cancellation races.

This is only the admission primitive: it is not yet wired into ActionExecutor/FileSystemManager, does not interrupt an in-flight syscall, and does not complete CU-F. Production Workspace mutation dispatch remains closed. Local tests, Ruff, compileall and static/runtime validation were not run; no PASS is claimed. See ADR-080 amendment, Workspace Session contract and Validation Log.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (SOURCE + REGRESSION; VALIDATION NOT RUN)

Production AgentContainer no longer injects ActionExecutor/ActionValidator into WorkspaceToolHandlers. The handler defaults to a closed mutation execution gate and only exposes `execute_workspace_action` when explicitly enabled by an isolated regression harness. Direct handler invocation also checks the gate. This prevents a digest-approved Workspace mutation from becoming a production Tool while synchronous filesystem operations still lack hard deadline enforcement. The fixed-profile `run_workspace_tests` path remains separate and retains ProcessManager deadline enforcement.

Regression: `backend/tests/test_computer_use_workspace_tool_handlers.py`. Implementation commits: `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`, `c754865daf6644fbbf960a0baf124af16198a372`, `16e9731bd448ac44f2fa269aae1b16de4f2fa124`, `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`. Local tests, Ruff, compileall and static/runtime validation were not run; no PASS is claimed. CU-F remains in progress and production Workspace mutation dispatch remains unavailable.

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

## 2026-12-02 — macOS conditional signing-key correction reapplied (LOCAL VALIDATION PENDING)

The current `main` project file was re-inspected after the developer's Debug build failed during Xcode project loading. Three `CODE_SIGN_IDENTITY[sdk=macosx*]` keys were still unquoted and have now been quoted in OpenStep syntax. No app bundle was produced; rerun Xcode scheme discovery before the Debug build. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS project parser and scheme discovery validation PASS

Developer ran `plutil -lint` successfully and `xcodebuild -list` for both `macos/Runner.xcodeproj` and `macos/Runner.xcworkspace`; both commands resolved packages and discovered the `Runner` scheme. The project lists Runner, RunnerTests, Flutter Assemble and OfflineRuntimeService/Worker/Client targets. This is a parser/scheme-discovery PASS only. Debug build, signing, provisioning, effective entitlements and live XPC remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS Xcode project parser correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner project was not parseable because three macOS-SDK-qualified `CODE_SIGN_IDENTITY[sdk=macosx*]` keys used unquoted bracket syntax. All occurrences are now quoted as OpenStep property-list keys. The XPC build guide records the parser constraint and verification commands. The developer's pre-fix parser output located the first failure at line 680 and confirmed the local project file exactly matched the GitHub blob. Run local `plutil -lint` and `xcodebuild -list` after pulling; no post-fix PASS is claimed.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Documentation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI source slice (VALIDATION NOT RUN)

The Desktop now has an independent authenticated Workspace Operation list/decision client and a dedicated ConversationTimeline approval card. It is deliberately separate from Computer Use application Operation approval. It renders the Workspace intent, bounded Actions or fixed Python/pytest target, deadline and status, and sends only explicit exact-digest approve/reject decisions. The UI does not itself dispatch Workspace Actions or tests.

Implementation: desktop/lib/services/workspace_operation_service.dart, desktop/lib/main.dart, desktop/lib/widgets/conversation_timeline.dart.
Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart.
Validation NOT RUN; no PASS claimed. CU-F remains in progress.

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

## 2026-12-02 — Persistence regression assertion alignment (SOURCE; LOCAL REVALIDATION PENDING)

Developer run confirms recovery tests 8/8 passed and Ruff passed. Four persistence test errors/failures were due to stale expectations: two tests invoked a deepcopy getter on intentionally uncopyable state; an exact-dict validation rejects a dict subclass before reading overridden fields; and one assertion expected an obsolete diagnostic event name. Regression assertions were aligned with current defensive-copy and strict snapshot behavior. Revalidation remains pending.

Regression: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — RequestState persistence test isolation (SOURCE; LOCAL REVALIDATION PENDING)

Developer validation confirmed recovery tests 8/8 passing, but persistence tests were contaminated by files in the shared default `data/requests` store and three test methods lacked the `patch` import. Persistence tests now use a per-test temporary RequestStore fixture whenever they previously used the default store; `patch` is imported and the unused `Path` import removed. No post-change test or Ruff PASS is claimed.

Implementation: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Computer Use Request deadline guard regression source (LOCAL VALIDATION PENDING)

Two RequestStateManager regressions now cover the Session transition deadline guard: active deadlines permit a correctly bound transition, and expired deadlines are rejected. This protects the restored UTC comparison against future accidental comment/formatting changes. Developer-local test and Ruff validation remain pending.

Regression: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Request recovery follow-up corrections (SOURCE; LOCAL REVALIDATION PENDING)

The terminal-reconciliation regression now uses a temporary RequestStore to avoid collisions with persistent developer-local state. The Computer Use deadline guard's UTC comparison was restored as executable code; a Ruff inline comment had accidentally commented out the comparison and caused all deadlines to be treated as elapsed. Python 3.10-compatible `timezone.utc` remains with targeted UP017 suppressions. Local unittest and Ruff revalidation are pending.

Implementation: `backend/agent/core/request_state.py`.
Regression: `backend/tests/test_request_state_recovery.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — RequestStateManager Ruff remediation (SOURCE; LOCAL REVALIDATION PENDING)

RequestStateManager lint findings were addressed by standard-library import cleanup, ClassVar annotation, equivalent conditional simplification, and explicit Python 3.10-compatible UTC handling and explicit BLE001 rationale at fail-closed persistence/injected-callback boundaries. The trailing-Z parser normalization remains explicit to preserve Python 3.10 compatibility. Developer ran the focused recovery suite before this cleanup (8/8 passed), while Ruff reported 28 findings. No post-cleanup validation has been run; local Ruff and unittest revalidation is pending.

Implementation: `backend/agent/core/request_state.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS XPC signing inheritance and reconciliation diagnostics (SOURCE; LOCAL VALIDATION PENDING)

The Xcode project now resolves one Apple Development identity and developer-selected Team ID at project scope so Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient inherit the same signing team. Per-developer Team ID is supplied through ignored `desktop/macos/Runner/Configs/LocalSigning.xcconfig`; no personal Team ID is stored in the repository. The developer reports the dedicated App Groups capability is enabled in Xcode. Actual provisioning, signed embedded products and live XPC still require local macOS validation. Request terminal reconciliation now ignores ordinary Requests and valid nonterminal Computer Use Requests without noisy mismatch diagnostics, with regression source added. Validation remains pending; execution_enabled=false and installation/Registry activation remain blocked.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`, `desktop/macos/Runner/Configs/`, `backend/agent/core/request_state.py`.
Regression: `backend/tests/test_request_state_recovery.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Batch 3 chunked wheel transfer implemented (EXECUTION GATE CLOSED)

Added the exact wheel descriptor inventory (filename, size_bytes, sha256), 256 KiB sequential XPC chunk writes, final SHA-256 verification, exact directory inventory checks and Runner XPC client APIs. macOS uses CryptoKit SHA-256; the pure-Swift fallback passed the Linux harness. StageStore and XPC source now support prepare, chunk transfer, verification and discard. Seventeen Linux XCTest harness cases passed across StageStore and protocol descriptor suites; the repository RunnerTests source contains 55 uniquely named tests. CPython/pip command dispatch, validated Runtime output transfer, Backend adapter, App Group provisioning and macOS signing/XPC tests remain pending. execution_enabled=false and Registry activation remain blocked.

Implementation: desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeSHA256.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 App Group stage ownership/cleanup source (LINUX HARNESS PASS; INSTALL EXECUTION DISABLED)

Added bounded XPC prepareStage/discardStage operations and a descriptor-relative stage store. Stage requests bind request ID, stage ID and 64-hex bundle fingerprint; stage creation writes the exact bounded request as a private owner marker. App Group paths are opened with O_NOFOLLOW, stage directories are private, active stages are capped at eight, and recursive discard is bounded and never follows symlinks. The XPC Runner client validates stage prepare/discard responses. Nine source-equivalent XCTest cases passed in the Linux Swift harness, including owner-marker retention on cleanup failure and symlink/permission validation of the App Group root. macOS Xcode/XCTest, App Group provisioning and live XPC remain pending. Wheel transfer, CPython execution, Backend adapter and Registry activation remain blocked.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker probe hardening source (LINUX SOURCE CHECKS PASS; EXECUTION DISABLED)

Hardened the fixed Worker path check against symlinked Contents/Executables directories and capped probe stdout at 513 bytes. Added capability regression coverage for worker_ready=true while execution_enabled=false. RunnerTests contains 41 uniquely named test methods. Linux parser/type-check and direct protocol/signing/probe harnesses passed on source-equivalent copies; macOS Security.framework, Xcode, XCTest, live XPC, effective sandbox enforcement and network/filesystem confinement remain pending. Package execution and Registry activation remain disabled.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker runtime entitlement probe source (LINUX SOURCE CHECKS PASS; EXECUTION DISABLED)

Added a bounded runtime probe that launches only the fixed embedded Worker executable with --protocol-version after strict static signature validation. The Worker reports its App Sandbox, inheritance and network-client entitlement values; the service accepts only an exact bounded response and may report worker_ready after the probe passes. execution_enabled remains false. Linux parser/type-check and direct probe harness passed on source-equivalent copies. macOS Security.framework, Xcode, XCTest, actual inherited sandbox enforcement, network denial and filesystem confinement remain unvalidated. No install command, stage transfer, Backend bridge or Registry activation is enabled.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorker.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease ownership and startup recovery (SOURCE; VALIDATION NOT RUN)

Workspace Operation execution claims now carry a non-renewable opaque Lease bounded by the approved Operation deadline (maximum 300 seconds). Only the holder may record terminal results before expiry; public get/list responses do not expose the token. Backend startup recovers expired and legacy lease-less executing records to `outcome_unknown` without replay. Regression source covers lease ownership, expiry, public projection privacy and startup ordering.

Implementation: `backend/agent/computer_use/workspace_operation_store.py`, `backend/main.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`, `backend/tests/test_main_lifespan_recovery.py`, `backend/tests/test_main_lifespan.py`.
No tests, lint, compile or runtime validation were run. Workspace Action and ProcessManager execution remain disabled.

---

## 2026-12-02 — Batch 3 Worker static signature preflight source (LINUX SOURCE CHECKS PASS; RUNTIME GATE CLOSED)

Added fixed-path embedded Worker file checks and strict Security.framework signature validation against the expected Worker identifier and Team ID. Shared signing-metadata policy requires App Sandbox and sandbox inheritance and rejects network/extra entitlements (including debug attach). The helper is compiled into the service target and RunnerTests. Linux parser/type-check and direct policy harness passed on source-equivalent copies; macOS Security.framework, XCTest and signed-bundle validation remain pending. This is not effective sandbox verification. The service continues to advertise worker_ready=false and execution_enabled=false; Worker launch, stage ownership/transfer, Backend bridge and installation remain blocked.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 bounded Worker protocol v1 source (LINUX STATIC/HARNESS PASS; EXECUTION DISABLED)

At that initial protocol milestone, added typed bounded Worker request/response models with a six-field schema. The current v1 request has since been expanded to seven exact fields by adding a 64-hex bundle_fingerprint for stage ownership; validation retains the closed command enum, fixed opaque identifiers, timeout bounds, and sorted unique basename-only wheel inventory. Added RunnerTests regression source. Linux Swift syntax/type-check and direct protocol harness passed; XCTest and macOS/Xcode integration remain unrun. The executable remains identity-probe-only; XPC dispatch, worker signature/effective-entitlement verification, App Group stage ownership/transfer and Backend integration remain pending. Execution and Registry activation remain blocked.

Implementation: `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`.
Regression: `desktop/macos/RunnerTests/RunnerTests.swift`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction (SOURCE + REGRESSION; LOCAL VALIDATION NOT RUN)

Corrected `WorkspaceOperationStore._exclusive_lock`: the context manager now acquires the existing per-instance reentrant thread lock before opening and taking the persistent OS lock, instead of recursively invoking itself. Added regression source asserting that a transaction creates a regular, non-symlink lock file. No tests, lint, compile, static checks or runtime validation were executed; no PASS is claimed. Workspace mutation and process/test execution remain disabled. Worker-lease-aware recovery and ActionExecutor/ProcessManager dispatch remain pending.

Source commit: `588aea42ea11261abaf0dedf62c5fd450d54439c`. Regression commit: `a4382319e0e5902bda4919e162fd480a3bf3ff76`.

## 2026-12-02 — ADR-080 CU-F closed Workspace proposal parameter contract (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The nested `actions[].parameters` schema is bounded and closed. The trusted Store enforces exact per-Action required/allowed fields for create, write, delete, move and directory creation, including bounded string content and lowercase SHA-256 validation. Regression source covers supported shapes and malformed/missing/extra parameters. Workspace mutation execution remains disabled. Local validation is pending developer-run tests; no PASS is claimed.

Implementation: `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_operation_store.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

## 2026-12-02 — Batch 3 inherited worker executable scaffold (SOURCE + REGRESSION SOURCE; EXECUTION DISABLED)

A dedicated `OfflineRuntimeWorker` command-line target is now a dependency of `OfflineRuntimeService` and is embedded in the XPC service Executables directory with code-sign-on-copy. Its entitlements declare App Sandbox plus `com.apple.security.inherit` only. A shared bounded protocol helper accepts exactly `--protocol-version`, returns protocol-v1 identity with `execution_enabled:false`, and rejects all other arguments; RunnerTests regression source covers these cases. XCTest/local build/signing/effective-entitlement/XPC validation was not run. The service does not launch or verify the worker, so `worker_ready=false` and `execution_enabled=false` remain invariant. Diffusers installation remains BLOCKED.

Native contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Project status: `docs/00_PROJECT_CONTEXT.md`.
Implementation plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-02 — Batch 3 native XPC service foundation (SOURCE COMMITTED; EXECUTION DISABLED)

A dedicated no-network App Sandbox XPC service target is embedded in the macOS Runner bundle. Runner and service enforce reciprocal code-signing requirements bound to exact bundle identifiers and the build Team ID. Runner Debug/Profile/Release and the service now carry the dedicated `group.dev.miladshz.myagent.offline-runtime` App Group entitlement; the service reports whether its container root is a real non-symlink directory. The only method remains a read-only capability handshake; worker and execution remain disabled. App Group provisioning, stage ownership/transfer, inherited worker, bounded execution protocol, Backend bridge and macOS integration validation remain pending. Diffusers installation remains BLOCKED.

Native contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Project status: `docs/00_PROJECT_CONTEXT.md`.
Implementation plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-02 — ADR-130 CPython install-only runtime candidate validated locally (PACKAGING PENDING)

Developer-supplied macOS evidence reports matching publisher/local SHA-256 for immutable PBS release 20261124 CPython 3.14.10 ARM64 install-only asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz` (asset ID 788331023; 27,090,882 bytes; SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`). Archive-link scan, arm64/macOS 11.0 Mach-O review, core imports, venv/pip and relocation were reported successful. This supersedes the full archive as acquisition choice. Because install-only omits PYTHON.json, record pinned release/asset provenance and preserve applicable license notices. Compliance/dependency review, local packaging/build validation, signing and XPC integration remain pending. The pinned install-only runtime acquisition/staging source is committed in `backend/scripts/package_macos_backend.sh`; it has not been validated in a local Xcode build. Diffusers installation remains BLOCKED. This is user-supplied local evidence, not assistant-run validation.

Architecture: ADR-130 in `docs/03_ARCHITECTURE_DECISIONS.md`.
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Conversation-owned execution metadata routing (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Requests carrying a `conversation_id` now use a request-local transient execution context and do not read/write ProjectContext. The normal Provider execution and validated Action lifecycle remains unchanged. Requests without a Conversation ID retain ProjectContext persistence.

Implementation: `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`.
Regression: `backend/tests/test_request_worker_context_scope.py`, `backend/tests/test_execution_engine_context.py`.
Source commits: ExecutionEngine `bd9520edc55f92ba93860575042517cbad82092a`, naming follow-up `46fa7d25bb812caad842d161bf8ced5b7659ef9a`; RequestWorker `29bf0f3a1042ceedb8c79444fd8daaac52fdc768`.
Test commits: RequestWorker `902419ae0655c399e0a8ad8a7c65fa4c95e3d104`; Engine context regression `63b5298be428c1d2bc1bc187d5fb08384c0868f5`, import cleanup `1466da49a0d7286d931acb9e934717497111d9e4`, execution-path assertion `691ca990a0ed4431e69c9e0a4a2fcad58e526bcf`.
Ruff follow-ups: RequestWorker cleanup `a866af9f5193a12bdf3d6c3f9fc6db317b6bcd72`; test ClassVar fix `f7b1005034dbb5c90005ab37e3492a6d9a2d3876`.
Local validation pending; no PASS claimed.

---

## 2026-12-02 — ADR-080 CU-E code implementation complete

The single, fixed CU-E implementation scope is complete on main. All eight normative CU-E feedback-routing/continuation items and the applicable fixed-scope lifecycle/recovery amendments have committed source implementations. The completion review found no remaining code item within the locked CU-E scope.

Tests and validation were NOT RUN. No PASS or correctness claim is made. CU-E is not reopened or split into another batch; any new requirement needs a separate explicit project-owner decision. This status is limited to CU-E code implementation and is not full ADR-080 end-to-end acceptance.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The shared live/startup feedback-ledger selector now accepts only terminal Operation outcomes `succeeded`/`failed` and ApprovalDecided decisions `approved`/`rejected`. Invalid older candidates fail closed instead of being hidden by a later valid event.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`; regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
Validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-130 bundled CPython prerequisite for XPC worker (IMPLEMENTATION BLOCKED)

Repository inspection found that the packaged Backend is a PyInstaller `--onedir` frozen executable; `sys.executable` is its bootloader, not a Python CLI. The selected runtime candidate is Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882` bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. The install-only archive omits `PYTHON.json`; provenance is pinned by immutable release/asset identity and digest. The packaging script contains source logic to acquire, verify and stage the exact runtime while validating archive members and preserving notices. Local packaging/Xcode/signing validation, license/SBOM and dependency review, App Group, inherited XPC worker and Backend bridge remain pending. Seatbelt stays fail-closed and Diffusers installation remains BLOCKED.

Architecture: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-130).
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-129 macOS offline installer isolation redesign (DESIGN ACCEPTED; IMPLEMENTATION PENDING)

The developer's macOS 27.2.1 probes confirm narrow Seatbelt read rules abort; root-wide read policies work diagnostically but are not production-safe. The current runner remains fail-closed. The next implementation direction is a dedicated no-network App Sandbox XPC service, a dedicated offline-staging App Group and a separately signed inherited worker. Native helper, signing, Backend integration and local macOS validation remain pending. Diffusers offline installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.

Architecture: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-129).
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Project/Conversation context deletion lifecycle fix (SOURCE + REGRESSION; VALIDATION PENDING)

Project deletion now invalidates the ExecutionEngine's cached ProjectContext under the context-resolution lock before deleting the durable Project record. Stale in-flight references cannot recreate the deleted context. Conversation deletion continues to remove only the exact Conversation transcript/context record. Workspace files are preserved. Regression sources cover stale ProjectContext writes and post-deletion Conversation context access.

Implementation: `backend/agent/context/project_context.py`, `backend/agent/execution/execution_engine.py`, `backend/api/project.py`.
Regression: `backend/tests/test_execution_engine_context.py`, `backend/tests/test_conversation_store.py`.
Source commits: ProjectContext `b993916239332fbf27018abfcd728cdcbc365fb5`; ExecutionEngine `f6507791373516cd8639142e9f30aae29391c026`; Project API `a0f32a4f1ddeeaa7010baa7864d599d56ea3f2e5`.
Regression commits: execution-context tests `6745ca56bb360ab3eb8ba80ef6ba0f019e50d9dd`; conversation-store tests `3b118f34a6522d49ba463c576e8b550b2577a63c`.
Local validation pending. Existing legacy `default` Project history has not been purged; no user data was reset. The generic-chat-to-project-history classification issue remains separately unverified and is not claimed fixed by this deletion-lifecycle change.

---

## 2026-12-02 — ADR-080 CU-E isolated Session startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

SessionStore startup recovery now isolates ordinary per-Session load, validation and transition failures, increments `rejected`, logs only Session ID and exception type, and continues independent candidates. BaseExceptions propagate; no unknown Operation is replayed or force-terminalized.

Implementation: `backend/agent/computer_use/session_store.py`.
Regression: `backend/tests/test_computer_use_session_store.py`.
Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up: `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — CPC-001 ChatGPT outbound prompt mismatch code-unit diagnostics (SOURCE + REGRESSION; VALIDATION PENDING)

The ChatGPT WebView bridge now records a bounded numeric UTF-16 code-unit window (maximum 12 values) for the expected and captured prompt beginning at the first differing index. Prompt text and request-body content are not logged. The outbound acceptance gate still requires exact full-string equality; no relaxation or provider success is claimed.

Implementation: `desktop/lib/services/webview_bridge_service.dart` — `eed05fc7a9927c7b1122dd6b2b82d751364b5fa1`.
Regression: `desktop/test/services/webview_bridge_service_test.dart` — `c7ea13fcdb87ac3ab73e2b2ea640e9ec58aae8a9`.
Local validation pending. CPC-001 Batch 5 remains ACTIVE.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Task-level Session persistence is now serialized against Request cancellation/terminalization under the Request admission lock. Only an exact Request in its initial `created` state can create the Session. Terminalization-first rejects Session creation; Session-first ensures the later terminal callback can reconcile the durable Session.

Implementation: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
Regression: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commits: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
Regression commit: `483d4cf54df371f806ed8fe0e333e91458a308b7`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E Task-level Session admission Request proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner Session admission now rejects custom Request mappings and non-built-in embedded Request identities before comparison. Immutable Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware timestamps and supplied Task postcondition manifests are type-fenced before Session-store creation.

Implementation: `backend/agent/task_runner.py`.
Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commit: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression commit: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — Diffusers Seatbelt symlink regression test correction (SOURCE + TEST; INTEGRATION BLOCKED)

Latest developer-local validation after pulling `8bc785873`: 2 failed, 11 passed, 1 warning. The macOS venv bootstrap still reports EPERM for `/opt/homebrew/opt/python@3.14/bin/python3.14`. A separate unit test incorrectly omitted the macOS `/var` symlink from expected path components; corrected to include it when present. This correction only fixes the test expectation and does not resolve the Seatbelt denial. Ruff passed; compileall and git diff check emitted no diagnostics. Revalidation pending. Diffusers Batch 3 remains PARTIAL/BLOCKED; no install, Registry activation or MPS inference is claimed.

Test correction: `backend/tests/test_diffusers_offline_sandbox.py`.
Commit: `df24e649a717a08f0e84ecaeb1b1722b9d039502`.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Terminal cleanup retry now rejects Request mapping subclasses and non-built-in lifecycle status values before field-driven comparisons or terminal membership checks. Startup terminal reconciliation requires exact built-in live Request dictionaries and exact built-in snapshot/live status strings before comparison. Malformed candidates cannot trigger custom mapping accessors/equality or terminal callbacks; pending candidates remain pending and independent valid Requests continue.

Implementation: `backend/agent/core/request_state.py`.
Regression source: `backend/tests/test_request_state_response_contract.py`.
Source commit: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`. Regression commit: `ba95b107662247b52916aa81c36e52ca0c64f88d`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — Diffusers Seatbelt Homebrew symlink metadata follow-up (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The macOS offline sandbox now identifies exact symlink vnode components along verified host Python executable paths and grants metadata-only access to those exact components. This addresses the observed BINDIR traversal through Homebrew's `opt/python@3.14` and `bin/python3.14` symlinks without granting a Homebrew subtree. Regression coverage was added. The preceding local run on the prior revision failed 1/12 integration tests (11 passed); Ruff passed and compileall/diff-check emitted no diagnostics. This follow-up has not yet been locally validated. Diffusers Batch 3 remains PARTIAL/BLOCKED; no install, Registry activation or MPS inference is claimed.

Implementation: `backend/agent/inference/diffusers_offline_sandbox.py`.
Regression: `backend/tests/test_diffusers_offline_sandbox.py`.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence

Session reconciliation now validates the canonical digest-bound terminal feedback proof and complete verified Action outcome ledger before replay return, Session lifecycle transition or Operation-fence release. Empty/forged terminal attestations fail closed without Session mutation. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0. Regression: bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding

Session reconciliation replay now requires the durable OperationVerified/Reconciled event to match both the exact Operation ID and the authoritative terminal Operation status. Malformed or mismatched outcome proof fails closed. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6.
Regression: 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences

Terminal Operation verification now validates exact request/Operation/Request/Session identities and type-fences Action Ledger, evidence metadata and the post-claim verifier envelope. The live feedback handoff no longer releases Request Operation scope without exact matching durable Session event-ledger proof. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0.
Regression commit: 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences

Startup Request snapshot filtering now rejects mapping subclasses and validates lifecycle status type before comparison. Feedback claim rereads after a rejected atomic transition now validate exact Request and claim identity fields before duplicate-dispatch classification. Malformed proof cannot trigger custom equality, Worker submission or claim cleanup. Regression source is committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4.
Regression commits: 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 focused validation recorded; installation remains BLOCKED

Focused developer-local regression suite: **181 passed, 2 warnings, 19 subtests passed**. Targeted Ruff passed; compileall and `git diff --check` completed without diagnostics. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`. This is a focused source/test PASS only. Batch 3 remains PARTIAL/BLOCKED by target-host Seatbelt SIGABRT (-6) and outstanding human wheel security/publisher review; no real install, Registry activation or MPS inference is claimed.

Source/test commits: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`, `bb67c5b88a6bef6a672e354abcb137d1b6714530`. Documentation commits: Validation Log `cd116c879ba2352a661d8d5c47e38fae7db75257`, Changelog `6789f65b7095d3ad55bf1524b61a3b70ee474b69`, Roadmap `349f376e26e3bc597cf648b05c2b9e74c3c43a2e`, Project Context `1b1b7ec00a0d8a54a09df0a92fbc106477fabae1`.

---


## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence

Central feedback resume and startup recovery now require exact built-in ledger lists, event dictionaries, event-type strings and payload dictionaries. Candidate Operation IDs/status/decision/digest values are type-checked before comparison; feedback projections and outcomes are type-fenced before consent-branch selection. Malformed proof fails closed and startup recovery continues independent candidates. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence

Startup Request recovery now rejects custom mappings and validates exact built-in Request-store key, embedded Request ID, lifecycle status and feedback-claim metadata before comparison/classification. Malformed claims cannot receive the specialized feedback interruption reason; valid claims are preserved and never replayed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.

---

## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence

The atomic scope-release/feedback-claim and final Worker admission boundaries now reject custom Request mappings, type-check lifecycle/claim strings before equality, and require execution admission absent/`None` or explicitly false. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `154c26b3ddd56420c9525673c7e7d835bfae9447`, compatibility follow-up: `791fdbd2da8da992079fec2f839bfbda43855498`; regression: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.

---

## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence

The retained compatibility feedback-claim preparation helper now requires exact built-in Request ID, Operation ID and feedback digest strings and validates stored Request/status/Operation/claim identity fields before equality. Invalid values fail closed without mutation or persistence. Production feedback admission continues through the atomic scope-release/claim transition. Regression source is committed; validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression: `1b09016f6eed4abeb97445d98ed611fd9a235139`.

---

## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence

The final known pre-registration Worker-refusal cleanup boundary now requires exact built-in Request ID, Operation ID and feedback digest strings, and validates stored Request/claim field types before equality. Invalid values fail closed without mutation or persistence. Regression source is committed; validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `5ec77784da0786d142c0315a00d29193f07c3845`; regression: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.

---

## 2026-12-01 — Diffusers Batch 3 offline Consent integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING; INSTALLATION BLOCKED)

The existing Managed Offline Runtime Installer is now connected to the candidate-bound Runtime Consent lifecycle through a source-specific offline bundle identity. A selected archive is copied into private app-state storage at a digest-addressed path, then verified against the caller-supplied detached SHA-256 and the strict archive/manifest/lock/wheel contract. Consent binds the exact bundle fingerprint, archive SHA-256, archive size, CPython 3.14 identity, target and deterministic candidate fingerprint; it does not reuse PyPI candidate semantics.

A dedicated local review API accepts the selected archive path and detached digest. Decision-time resolution re-verifies the stored archive and reconstructs the review; the approved-install path repeats verification and installed-version baseline checks immediately before consuming the one-time approval. The existing managed offline installer remains the only installation path, and the API verifies the resulting inactive Registry record against the same bundle provenance fields. Review metadata reports integrity-only trust, false publisher-identity/signature claims, installable=false and approval_ready=false. Approval is rejected until wheel security review is approved and the execution-isolation gate is available.

**Validation:** New Consent/store/API regressions have NOT been run locally. The developer-reported 78-test focused suite from the previous turn predates these changes and is not evidence for this integration. The target-host Seatbelt preflight remains blocked with SIGABRT; no package execution, real installation, Registry publication, Runtime activation or inference is claimed. Desktop bundle-selection UI remains Batch 4 work.

Source anchors: store 72cf2d7567e63ad624bae4aec0ed013238e99f41; Consent workflow b59008118e56ecf6d7e7e613e2a37b4cab834ac1; provider 12cb3f51cc1ee56531bce01ae62440118b5ff9b6; API 8f61a552d90ef5a8361f12b777596442b67f9977. Regression anchors: store 1bdd38941ced058a9e5e1a8e340952030ab59c0d; workflow f3bd29b44893462d0ab34bb5e43b4d7fcd968c8e; provider 861cb18c6e033a1a3f7a0b03f6e19453578e08ae; API f899c12e39b40238d2aa1bb05e9b6a29ddac34ca.

Architecture decision: docs/architecture/ADR-128-diffusers-offline-bundle-consent.md (indexed in docs/03_ARCHITECTURE_DECISIONS.md). See also the Diffusers offline implementation plan, offline bundle contract, Runtime package installation contract, Runtime install Consent API contract and Validation Log.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume API now rejects string-subclass Request/Operation identifiers and type-checks the initial stored Request ID, lifecycle status and optional Operation-scope ID before equality. Malformed identities fail closed before Session/ledger reads or claim/Worker/Provider work. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `e682f228a37ff629c7e212368669f6be5974c487`; regression: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation (ACTIVE; NOT CLOSED)

Focused developer-reported validation: Desktop WebView bridge and Chat image-asset tests **57 passed**; Backend Provider output ingress and Chat asset API tests **28 passed, 1 non-blocking AnyIO warning**; targeted Ruff and compileall passed. These are focused local suites only. Full Backend/Desktop regression, selected local-model non-regression, all-five-Provider live smoke, and actual image rendering in the same Chat conversation remain pending. Batch 5 is ACTIVE; CPC-001 is not closed. Canonical status and acceptance gates: `docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md`; evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The atomic feedback-claim transition and Worker dispatch-admission fence now require exact built-in string Request ID, Operation ID and feedback digest values. Stored Request/claim identifiers are type-checked before equality, and pre-queued Worker submission rejects string subclasses before task lookup/registration. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`; regressions: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup terminal reconciliation and in-process cleanup retry now require exact built-in string Request identities before comparing live state with Request-store keys. Invalid pending cleanup keys are skipped; non-string embedded identities fail closed without invoking custom comparison, while independent terminal candidates continue. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The four non-ChatGPT cloud WebView response paths now use Provider-specific assistant selectors and content boundaries instead of whole-page body text. The extractor selects the last visible assistant root, removes nested duplicate matches and hidden UI/accessibility content, and returns bounded response text. The DOM completion observer uses the same selector profiles and supports appended turns and in-place updates. ChatGPT keeps its correlated network/SSE response path; non-target providers are unchanged. Source: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot); deduplication: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication); non-target compatibility: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`; tests: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`; protocol: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`. Local validation is pending; live Provider UI verification remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation (SOURCE + REGRESSION; FOCUSED DESKTOP VALIDATION PASS)

Desktop now validates the active WebView hostname against the selected cloud Provider before composer mutation or prompt injection. All five Providers and short/canonical IDs are mapped; cross-Provider origins, lookalike suffixes and non-target IDs fail closed with `provider_host_mismatch`. Source: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`; regression: `33bef7113b8de6234632f3c2ef3adc76d343a209`. Protocol: `7ff172e252787088d6c115854db98554e1b61c81`. Developer-reported focused Flutter command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` passed **56 tests** (`00:01 +56: All tests passed!`). Live WebView validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 stable DOM completion provenance gate (SOURCE + REGRESSION; LOCAL RETEST PENDING)

Desktop generated-image capture now requires a stable request-correlated DOM completion probe, hidden Stop control, enabled Send control, connected fresh assistant node and positive completion timestamp. Final capture metadata is bound to the probe Request ID and generation and is rejected if any completion fact is stale or incomplete. Source: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`; regression: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`. Local focused retest is pending; live Provider UI validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable durable feedback event entries (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now normalizes ordinary exceptions raised while reading event/payload fields during feedback-event selection. An unreadable event proof returns `feedback_event_ledger_unavailable` and cannot reach feedback validation, claim mutation, terminalization, Worker registration or Provider continuation. Added regression coverage.

Source: `5d68f0986cff58dac32054bb053419c150b7fe82`; regression: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request/Session proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now catches ordinary exceptions raised while validating the immutable Request/Session binding, deadlines and idle Session lifecycle. It returns `feedback_binding_or_lifecycle_unavailable` before event-ledger access or downstream work; established invalid-value and mismatch classifications remain intact. Added regression coverage for an unreadable Session lifecycle field.

Source: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`; regression: `b98b5f9ef54705a2771b41a857f7b993520c323f`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable Request feedback-proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed if the returned Request snapshot raises during identity, lifecycle or Computer Use eligibility field access. It returns `request_state_unavailable` and stops before Session reads, claim mutation, Worker registration or Provider continuation. Added focused regression coverage.

Source: `92c554fe441f3fb39852f76286739256f5f22f3e`; regression: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E isolate startup feedback candidate extraction failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now isolates failures while reading Request ID or Computer Use eligibility from one startup snapshot. A malformed candidate is rejected with metadata-only diagnostics while independent Requests continue through the central feedback proof path. Added regression coverage for candidate field-access failure and independent continuation.

Source: `11ca47a5df6bd88a5e25372cad92592f787e23b0`; regression: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now handles an ordinary exception from the initial Request snapshot enumeration as one aggregate rejected recovery result and exits before Session/Worker/Provider side effects. Added regression coverage for result counters, redacted diagnostics and no downstream calls.

Source: `11a60204ee48542f00a6707710e41e9578b0d920`; regression: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Isolated per-candidate live Request snapshot failures in both generic interrupted recovery and durable Computer Use completion recovery. Unreadable Requests remain unchanged and independent candidates continue. Added two focused regression cases.

Source: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`; regression: `01d827292599ef16cbc377544418055fe9b094eb`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.reconcile_terminal_requests` to revalidate exact live Request identity and isolate each live snapshot copy. An unreadable terminal candidate remains in the in-process cleanup retry set while independent candidates continue; callbacks remain outside the admission lock. Added a focused regression for copy failure, identity drift and independent continuation.

Source: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`; regression: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight (LOCAL VALIDATION PENDING)

Centralized image-capable Provider host mapping and host validation, added exact Request ID correlation to capture metadata, and added bounded generation/image-count checks. Desktop regression source now covers the four image-capable Providers across short/canonical IDs and mismatched Backend correlation. This is source-level preflight only; live provider DOM selectors, all-five-provider smoke paths and actual same-conversation image rendering remain pending. Local validation is not run; live testing remains deferred until all CPC batches are implemented.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Implemented image-only output enforcement for the four cloud WebView profiles whose fixed capability metadata declares image generation: ChatGPT, Gemini, Copilot and Perplexity. Claude is excluded. Explicit image-only requests receive a dedicated Provider prompt instruction; verified outputs return opaque image markers only plus typed image artifact metadata. Missing/unverified media fails closed with an empty result. Explicit text-companion requests retain text-plus-image behavior. Execution and response-only paths share the enforcement helper. Existing authenticated asset ingress and Desktop marker rendering are reused. No local-model inference, routing, runtime, adapter or output path was changed.

Regression tests cover provider capability scope, explicit text companion intent, prompt enforcement, typed media-only response and fail-closed missing media. Developer-local pytest, Ruff, compileall and diff-check are pending; no PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented. See CPC-001, Provider Contract and Validation Log.

## 2026-12-01 — ADR-080 CU-E terminal cleanup retry isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.retry_terminal_cleanup` so one malformed, identity-mismatched or uncopyable terminal Request cannot abort cleanup retries for independent Requests. Candidate validation and isolated snapshots remain under the Request admission lock; callbacks remain outside it. Unreadable candidates stay pending. No Provider/Tool/Action replay is introduced.

Source: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`; regression: `eb035fda66871af04815205bc29b7cd4820e9a62`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E preserve Request after uncertain Session completion recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the durable Session completion callback raises an ordinary exception, its commit outcome is treated as indeterminate rather than as a confirmed refusal. RequestStateManager now leaves that Request unchanged and continues recovering independent candidates. This prevents a possibly completed Session from being paired with an interrupted Request failure. Diagnostics remain limited to Request ID and exception type.

Source: `backend/agent/core/request_state.py` — commit `3aeaa26036e3cb6b3d71226e0b4b24148b2751be`.
Regression: `backend/tests/test_request_state_persistence.py` — commit `b045ae6b343133fd9a76d4860a114b170cb17d0c`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract (FOCUSED LOCAL VALIDATION PASS)

Implemented deterministic CSV/XML artifact resolution and validation for the five bundled cloud WebView Providers only. CSV parsing is strict and requires rectangular rows; XML must be well formed and cannot contain DOCTYPE/ENTITY declarations. Matching outer format fences are normalized; malformed content, mismatched fences and surrounding prose fail closed. Provider identity is threaded through execution and response-only prompt/validation paths. Cloud strict artifacts suppress parser-derived Action proposals. The existing JSON/Python contract remains, and non-cloud providers retain their previous text/JSON/Python behavior. No local-model inference, routing, runtime, adapter or output path was changed.

Regression coverage includes cloud-only format resolution, local-provider text fallback, CSV/XML acceptance/rejection and ProviderBridge response behavior. Developer-reported macOS focused validation: **23 pytest tests passed** with one AnyIO/PytestRemovedIn10Warning; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Batch 2 focused automated validation is PASS. Live WebView smoke/E2E is deferred until all CPC batches are implemented. See docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md, docs/protocols/PROVIDER_CONTRACT.md and docs/history/VALIDATION_LOG.md.

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused local validation PASS

Developer-reported local macOS validation: focused pytest **31 passed, 1 AnyIO/PytestRemovedIn10Warning, 4 subtests passed**; targeted Ruff initially identified four import/unused-import issues, `ruff check --fix` corrected all four, and the follow-up Ruff check reported **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. The four Ruff cleanups are synchronized in source. Batch 2 focused source validation is PASS. The actual target-host bundle build is still pending, so no real release archive, installability, provenance approval, publisher identity, signature, security approval, Runtime activation or MPS/inference success is claimed. See the release-bundle protocol, implementation roadmap and Validation Log.

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 source + tests committed

Added a dedicated archive builder that reuses the existing macOS CPython 3.14 resolver, PyPI report, hash-pinned lock and downloaded wheelhouse. It creates the v1 self-contained release ZIP with exact manifest/lock/wheels members, a detached archive SHA-256 sidecar, and a release-bundle audit section. The completed archive is reopened and exact member set, manifest contract/fingerprint, lock bytes and wheel size/digests are verified. The legacy wheelhouse archive/audit output remains available for current provenance and structural-review tooling. The builder no longer installs/imports downloaded package code; the previous optional offline install smoke flag was removed because it did not establish the required macOS isolation boundary. Source and tests are committed; developer-local validation and a real target-host build are pending.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`. Build success does not imply installability, publisher identity, signature, security approval or Runtime activation. See `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-01 — CPC-001 Batch 1: Desktop Cloud Provider Legacy Isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The Desktop WebView bridge now enforces a Provider-scoped allowlist for the five bundled cloud integrations: `execution` and explicit `planning` remain supported; `semantic_admission`, `chat`, and `question` are rejected before controller lookup. The obsolete ChatGPT fresh-conversation reset state/sequence has been removed. Non-target WebView interaction modes and historical task-result rendering compatibility remain intact. No local-model source, routing, runtime, or adapter files were changed. Developer-reported focused Flutter tests passed (143); a subsequent `flutter analyze` completed with 140 info diagnostics and no reported errors or warnings. Dart formatting and live macOS WebView validation remain pending. Contract: [CPC-001](docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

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
Three regression cases cover pre-replace save failure, post-replace confirmation, and uncertain completion persistence without failure downgrade. Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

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

## 2026-12-01 — Diffusers validator test import-order follow-up (SOURCE + TEST COMMITTED; RETEST PENDING)

Developer-local run on the SIGABRT-isolation revision: 11 focused tests passed; Ruff reported one I001 ordering issue in the test module; compileall and diff-check emitted no diagnostics. Reordered the imported private helper within the existing import block only. Test commit: `389df75c8186246b9bce3546d62a6fce10df8842`. Ruff and complete focused checks, followed by the real wheelhouse retry, remain pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers validator test import-order follow-up (SOURCE + TEST COMMITTED; RETEST PENDING)

Developer-local run on the SIGABRT-isolation revision: 11 focused tests passed; Ruff reported one I001 ordering issue in the test module; compileall and diff-check emitted no diagnostics. Reordered the imported private helper within the existing import block only. Test commit: `389df75c8186246b9bce3546d62a6fce10df8842`. Ruff and complete focused checks, followed by the real wheelhouse retry, remain pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers sandbox SIGABRT isolation (SOURCE + REGRESSION COMMITTED; LOCAL RETEST PENDING)

The macOS disposable offline-install attempt returned subprocess status -6 with no output. The validator now performs a sandboxed interpreter/pip startup preflight and installs each wheel in its own pip subprocess, labeling every stage with the exact wheel filename. Subprocess diagnostics identify the stage, executable, exit status and signal (for example SIGABRT), with bounded output. Python faulthandler/unbuffered diagnostics are enabled. This isolates sandbox startup failure from a wheel-specific install failure. New unit tests cover SIGABRT identification and bounded diagnostics. Local pytest, Ruff, compileall, diff-check and real wheelhouse retry remain pending; no installation/MPS/CogVideoX/video-export PASS or Runtime activation is claimed. Source: `f6eb9407808e1dd3b4137baa8da02e1a861e2f82`; tests: `c4d2116dbd139f2d52d0f5cecb196f5ed7ffc6a2`.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator Ruff boundary correction (RETEST PENDING)

Developer-local focused tests passed (9 passed, one AnyIO/Pytest deprecation warning), but Ruff flagged BLE001 on the CLI's broad exception boundary. The broad catch is intentional at this command-line boundary so unexpected validator failures can be converted into bounded, redacted diagnostics rather than leaking a traceback or local paths. Added an explicit BLE001 suppression with rationale on that single boundary. Ruff, compileall, diff-check and the actual wheelhouse retry remain pending.

---

## 2026-12-01 — Diffusers offline validator diagnostic follow-up (SOURCE + REGRESSION COMMITTED; RETEST PENDING)

The developer's second real wheelhouse attempt still emitted only the generic offline_install_command_failed token. The validator now reports a nonzero sandbox subprocess exit status even when its output log is empty, and the CLI preserves bounded diagnostics for both validator errors and unexpected ordinary exceptions while redacting local paths and URLs. Added regression coverage for unexpected-exception sanitization. Focused tests, Ruff, compileall, diff-check and the actual wheelhouse retry remain pending; no installation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Backend test collection correction (RETEST PENDING)

The developer's full Backend pytest attempt stopped at collection due to two over-indented fixture assignments in `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Both were corrected on `main`; this is test-only and does not change runtime behavior. Full Backend retest remains pending. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Source commit: `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers offline validator remediation (REVALIDATION PENDING)

The initial macOS run exposed two test failures, three Ruff findings and a generic install subprocess failure with no captured diagnostic. Main now fixes duplicate project detection, the canonical macOS sandbox path test, CLI import ordering and test context style, and captures a bounded sanitized subprocess output tail for diagnosis. Corrected local pytest/Ruff/compileall/diff-check and actual wheelhouse validation remain pending. See docs/history/VALIDATION_LOG.md and docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md.

## 2026-12-01 — Diffusers disposable offline-install validation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A separate CLI now validates the exact Diffusers macOS ARM64 CPython 3.14 wheelhouse by installing it into a disposable venv with pip index access disabled and macOS sandbox-exec network denial. It checks pip consistency, exact versions, imports, CogVideoXPipeline, MPS availability and synthetic MP4 export; then deletes the temporary venv without touching the managed Runtime Registry or activating Runtime. The CLI requires explicit acknowledgement before executing unreviewed wheel code. This is not a security approval. Local validation and the actual wheelhouse install smoke are pending. See docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md, docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md and docs/history/VALIDATION_LOG.md.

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

The actual macOS ARM64 CPython 3.14 wheelhouse passed the non-executing structural review for all 49 wheels. Review queue: P0=5, P1=11, P2=33; all 49 remain pending human review. Focused tests (7), Ruff, compileall, diff-check and the real archive scan passed locally. This is not source-code review or malware analysis; no wheel was installed/imported/executed, and security approval, installability and Runtime activation remain false. Details and exact evidence: docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md, docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — Provider strict output-format enforcement (SOURCE COMMITTED; VALIDATION NOT RUN)

The shared cloud WebView Provider prompt now carries a locally resolved strict contract for explicit JSON-only and Python-source requests. ProviderBridge validates the final response and fails closed on malformed JSON, invalid Python syntax or surrounding prose. Ambiguous requests retain the text contract; image artifacts remain on ADR-127's typed media path. Other output formats remain prompt-enforced only.

Read next:
- `docs/00_PROJECT_CONTEXT.md` — current implementation and validation state
- `docs/protocols/PROVIDER_CONTRACT.md` — strict output-format rules and limitations
- `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-126 amendment
- `docs/history/VALIDATION_LOG.md` — explicit NOT RUN evidence

Tests and static validation were NOT RUN by explicit user instruction; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E startup recovery owner-binding fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup feedback recovery now checks the immutable Request/Session binding before reading the recovered Session event ledger. A mismatched or unreadable binding rejects only that Request with metadata-only diagnostics and skips both ledger inspection and central resume; subsequent Requests remain eligible for scanning. The central resume method still independently validates ownership, feedback digest and lifecycle.

Commits: source `910706617bc034dfda80f7dd18721656af7e24f9`; regression `8afb4709b322a8f3d750b06e1ad91d7307ae4e43`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard adapter-failure hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner's Request-locked feedback terminalization guard now catches every ordinary exception raised while re-reading and validating the exact Session snapshot. It emits only Request ID and exception type and returns a false guard result; Request terminalization and Operation-scope release do not occur when the durable Session cannot be revalidated. Regression source covers an unexpected adapter RuntimeError and confirms exception-detail suppression and no Worker submission.

Commits: source `5d44d97c8666d9a607d3fd87616fca349d642c49`; regression `74ee41887b7ed11108509b3ff47bd1e03afd819d`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup fail-closed (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now catches every ordinary exception from the initial SessionStore.find_by_request read, emits only Request ID and exception type, and returns feedback_session_unavailable. It performs no event-ledger read, scope release, Request terminalization, feedback claim or Worker/Provider dispatch after lookup failure. Regression source verifies metadata-only diagnostics and no downstream side effects.

Commits: source fe07f309dd440fcd217d890d66891439f436e08a; regression 6dc07681876aeab771a83f9620a43f51e38eb9c1. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E approval-rejection retry ledger hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

The already-rejected Operation retry path now verifies the exact Request/Session immutable binding and validates the complete durable Session event ledger before accepting an ApprovalDecided(rejected) event as CU-E retry evidence. Malformed ledger containers/entries fail closed; the same validated result is reused without a second read; lookup diagnostics expose only Request ID, Operation ID and exception type. TaskRunner remains the independent digest-bound feedback validator and atomic claim owner.

Commits: source a52163860dea016c42711c5ba4add2e0c1ebbf74; regression 6f82cf931d7a3612929d8ec3493cd16ce644de1c. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics (SOURCE; VALIDATION NOT RUN)

The approval-rejection and terminal Operation feedback API wrappers now log only Request ID, Operation ID and exception type; they no longer emit the caught exception text or traceback after TaskRunner's ambiguous submission boundary. Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff. Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E defer upstream Operation-scope release until feedback claim (SOURCE; VALIDATION NOT RUN)

Removed the ApprovalDecided(rejected) route's separate Request-scope release and taught OperationTerminalVerificationUseCase to retain the Request scope when the exact durable OperationVerified/Reconciled feedback event is present for a live, idle feedback Session. TaskRunner now owns the atomic scope-release + digest-bound feedback-claim save for both terminal Operation feedback and approval rejection. Terminal/non-resumable cleanup remains unchanged.

Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release + feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

The validated CU-E feedback admission transition now clears the matching Request Operation scope and persists the exact digest-bound queued feedback claim in one Request-store save. This replaces two independently persisted mutations that could leave scope released without a durable claim if the second save failed. Regression source covers the single-save success case and confirms a reported save failure leaves the in-memory Request unchanged; the durable file is an atomic old-or-new snapshot, never a partial scope/claim combination. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

Implementation:
- RequestStateManager: `3f2b2a5997cca24a0460dc2142f0333f0e5e3b61`
- TaskRunner: `75c77d736a6fd5c48b5a33f0506e8b2348f89139`
- RequestState regression: `bf87a2636106f8c22fad1cc7a38f7f8a514e5ccb`
- TaskRunner regression: `75e50026885febfa1d3ca47c73db5c0c4f1004c2`
---

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

Implemented the first connected source path for cloud WebView image output on `main` for the four providers whose fixed profiles declare image generation (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded): fresh assistant-node capture with request/capture-generation correlation; bounded JPEG/PNG/WebP extraction; authenticated Desktop upload to `POST /api/v1/chat-assets/provider-output`; Backend Request/conversation/Provider verification and full raster validation; transient generated asset metadata bound to capture generation; generation-scoped cleanup tombstones prevent late failed uploads from recreating orphan assets; ProviderBridge opaque asset-ID verification; and transcript marker extraction for the existing Chat image renderer. The Desktop bridge response contains only opaque asset IDs, never image Base64. Backend rejects stale/terminal/Computer Use requests, unsupported Providers, malformed media and mismatched asset references.

This remains PARTIAL. Provider-specific DOM selector compatibility, focused Backend tests/Ruff/compileall, Dart format/analyzer/Flutter tests, and live macOS proof that the actual image renders in the same Chat conversation are pending. Do not claim PASS or completion until those gates pass. See ADR-127 and the updated Chat Asset / Desktop WebView contracts.
---

## 2026-12-01 — ADR-080 CU-E unexpected feedback-ledger read failure hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path normalizes all ordinary Session event-ledger read exceptions to feedback_event_ledger_unavailable. It logs only Request ID and exception type and performs no Operation-scope release, Request terminalization, feedback claim preparation or Worker submission. Regression source added; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — Diffusers per-wheel Trust Decision gate (IMPLEMENTED; VALIDATION PENDING)

Implemented a review-only per-wheel evidence evaluator. PEP 740 reports bind the exact archive, builder audit, each wheel identity and the manually reviewed publisher-allowlist hash. Positive PEP results are accepted only when their expected repository matches that allowlist. The P0 external-attestation report binds the exact external policy. The evaluator rejects legacy unbound reports and never promotes global publisher identity, signing, installability or Runtime activation. Regenerate both evidence reports before running it. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers P0 test fixture correction (SOURCE COMMITTED; VALIDATION PENDING)

Fixed the synthetic P0 policy fixture by adding the mandatory per-package `policy_evidence` URLs and resolved the reported Ruff import-order/context-manager findings. Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`. Focused pytest, Ruff and compileall have not yet been rerun on this revision. No PASS is claimed; the real wheelhouse P0 audit remains pending. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — Diffusers P0 external-attestation verifier diagnostic fixes (SOURCE + REGRESSION; VALIDATION PENDING)

Corrected the Safetensors GitHub CLI selector conflict and classify only GitHub attestation-by-digest HTTP 404 responses as `external_attestation_not_found`. Regression source covers both cases. Developer's prior P0 run found no attestation for the queried Torch/Accelerate wheel digests and exposed the Safetensors CLI argument conflict. Corrected verifier has not yet been rerun on the actual wheelhouse; tests/Ruff/compileall/diff-check remain pending. No publisher identity, signing or installability PASS is claimed. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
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

## 2026-12-01 — Desktop Provider/WebView analyzer cleanup (SOURCE COMMITTED; VALIDATION PENDING)

A bounded cleanup addresses seven Flutter analyzer info findings in `desktop/lib/screens/provider_panel.dart` and `desktop/lib/services/webview_bridge_service.dart`: three interpolation findings in Provider UI and four unnecessary-escape findings in embedded WebView JavaScript. JavaScript string/regex behavior is preserved by correcting Dart-source escaping. The developer's pre-change full analyzer output had 144 info findings, zero errors and zero warnings; the remaining 137 info findings are outside this batch. Local formatting, targeted analysis and focused tests have NOT RUN after these commits. See `docs/desktop/DESKTOP_TESTING.md`, `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Source commits: `996e5ea245918f72c8195415f4d36c45af877faa`, `448e70a69e114e091c23acf00494a3e835f7be01`, `d4b5046a9fb424bf853e6d7e10177f04205d109a`.

---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner preserves the durable at-most-once feedback claim and re-raises an ambiguous RequestWorker submission exception, but now logs only Request ID, Operation ID and exception type. Raw exception messages and tracebacks are excluded because submission exceptions may contain sensitive feedback/provider payloads. Regression source asserts metadata-only logging while preserving exception propagation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — Diffusers External Attestation Audit (DESIGN ONLY)

A separate external-attestation audit is designed for the 20 wheelhouse distributions with no PyPI PEP 740 provenance. P0: torch 2.15.0, accelerate 1.16.0, safetensors 0.8.0. The design binds upstream GitHub Artifact Attestations/Sigstore evidence to exact local wheel SHA-256 and a separately reviewed repository/workflow identity; PyPI and external evidence remain separate channels. No implementation, live verification, install, signing, publisher identity promotion or installability claim has been made. Read `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`, `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now requires a read-only exact Session guard for pre-queued Computer Use feedback submissions. The guard executes under the Request admission/cancellation lock before Task registration and checks Session revision/lifecycle, Request binding and deadlines. Missing, false or exceptional guards create no Task; TaskRunner preserves the durable claim and fails the Request closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now runs a read-only exact Session guard under the same Request admission lock used to register the feedback continuation Task. The guard checks Session ID/revision/status, cancellation and active-operation state, Request/Session binding and deadlines. Rejection prevents task creation, preserves the durable claim and fails the parent Request closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now re-reads the owning Session under the Request admission lock immediately before Operation-scope release and feedback-claim persistence. Session ID/revision/status, cancellation state and active-operation fields must still match the snapshot whose durable feedback was validated. Stale Session state fails closed before claim or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now validates the complete durable Session event ledger before selecting a matching feedback event. A valid matching tail event cannot hide malformed earlier history; the whole ledger fails closed before Request/Operation mutation or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome after Task registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now distinguishes pre-registration failure from an exception after the local feedback Task is registered. The latter is treated as accepted; the Task-owned coroutine and durable at-most-once feedback claim are preserved, and no false Request terminalization is performed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup feedback recovery rejects malformed event-ledger containers and event entries before candidate selection. Recovery diagnostics expose only Request ID and exception type; raw exception messages and tracebacks are not logged. Regression source covers malformed event entries and sensitive exception-message suppression. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed with feedback_event_ledger_unavailable if the durable Session feedback ledger cannot be read or has an invalid top-level shape. No Request Operation-scope release, Request terminalization, feedback claim or Provider Worker task is created without readable durable proof. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence (SOURCE + REGRESSION CODE; VALIDATION NOT RUN)

A durable Session in `expired` state can no longer dispatch a Provider feedback continuation merely because its deadline timestamp remains in the future. Exact durable feedback and Request/Session binding are checked before the parent Request is terminalized; no feedback claim or Worker task is created. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now distinguishes durable user approval rejection from execution failure and prohibits repeating, paraphrasing, splitting, or automatically re-proposing the rejected Operation or an equivalent effect. Any later UI mutation still requires a new bounded Operation and separate explicit approval. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 8425da6e6146f4d5b0f3011b61f6accce6a6b147; regression: d1e4e178934627daef999bed77123d21565115f2.

---

## 2026-12-01 — Cloud WebView Provider output-only flow (SOURCE COMMITTED; VALIDATION NOT RUN)

ADR-126 defines immutable, code-owned Capability Profiles for the five built-in cloud WebView Providers. The profile API marks them code_owned, rejects manual overrides and Desktop renders them read-only. Generic user requests go directly through the local request gate and one shared output-only Provider prompt; non-executable requests use ProviderBridge.respond without chat/question/project labels. Explicit mission:/project: prefixes remain local compatibility commands.

Read next:
- docs/03_ARCHITECTURE_DECISIONS.md — ADR-126
- docs/protocols/PROVIDER_CONTRACT.md — active output-only prompt contract and media limitation
- docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md — fixed cloud provider specialities and official sources
- docs/protocols/REQUEST_LIFECYCLE.md — current local admission/response lifecycle
- docs/history/VALIDATION_LOG.md — source scope and validation evidence

Important: the generic WebView bridge remains text-oriented; image-only prompt instructions do not yet implement binary image/media capture or display. Backend tests, Ruff, formatting, compileall and live WebView/media E2E are NOT RUN. No PASS is claimed. Main source commit: 6ea29b881b61604fd934675207a38b1807117e7e.

---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Terminal cleanup retry now consumes isolated Request snapshots captured under the admission/cancellation lock. Startup reconciliation enumerates a consistent snapshot and revalidates live Request identity/status/Computer Use eligibility before invoking Session cleanup outside the lock. Regression source covers stale candidate rejection and callback mutation isolation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 75093e4197a372fa24bee7d715ce4bcad2f9e504; regression: b7b4abb3507b9b1485143bfaddc25bd468c9870d.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Interrupted Request recovery now captures a deep-copied candidate snapshot under the admission/cancellation lock, then re-reads and compares the live Request status under that lock before persisting failure. A concurrent transition is not overwritten; terminal cleanup remains outside the critical section. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: eabbb5347d9827da02cc170b9f74d0b6eb1b42ec; regression: 9e3566ef105a174ceb02f72fff0917d39746ac96.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Request restart recovery now gives a well-formed queued CU-E feedback claim the explicit failure reason computer_use_feedback_dispatch_interrupted, preserves the claim metadata and never replays the Provider continuation. Other/malformed interrupted Requests retain generic recovery behavior. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 0465444f1287a3b18a88dbde4cf9571cdf087bd8; regression: 080a749f9d18c774ebd2b199bfd5ee97092cb587.

---

**Commit evidence — implementation:** RequestStateManager `64b828ba88be31accaa123f7a26e60e0ae977c37`; RequestWorker `51da3414b83be720fbebbcef3cdc4141023d0f7a`. **Regression source:** Request-state concurrency/digest cases `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`; RequestWorker cancellation case `d406beb6aeee94030f9382b2f473133a62e4e441`. Validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The pre-queued feedback continuation now validates its exact durable claim and registers its local RequestWorker task under the same Request admission/cancellation lock. Cancellation either wins before task creation or observes the registered task. Regression source covers lock exclusion, digest mismatch and immediate cancellation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner startup feedback recovery now enumerates `awaiting_computer_use` Requests through a lock-consistent, deep-copied RequestStateManager snapshot. Request `get` and `list_requests` reads are synchronized with the same admission/cancellation lock. The snapshot is only a candidate list; each candidate still passes the exact durable feedback/digest/identity/lifecycle/claim checks in `resume_computer_use_feedback`. Regression source committed. Tests and static validation NOT RUN; CU-E remains PARTIAL. See `docs/00_PROJECT_CONTEXT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Task-level Operation proposal admission now requires the unique success-condition set to exactly match the trusted Action Descriptor Catalogue postconditions for the declared Action types and the independent terminal verifier's supported set. This validation runs for new proposals and idempotent retries before durable Operation creation or Request/Session binding. The terminal finalizer and macOS Operation-state adapter share one immutable condition-to-state mapping for the currently supported application_running and application_focused conditions. Regression source rejects unsupported and Action-unbound conditions; the valid lifecycle fixture now uses the canonical application_running condition. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Commits:
- OperationCoordinator admission fence: d5b772505b4130a592209bd6f409c801fce405b3
- Shared terminal verifier condition map: 2ef9d3f1c95a920b86cd548f9a73b92e79788f4a
- macOS verifier mapping alignment: e74bcaa3b5c8df299eb5d3049d6d0acfe49157eb
- Coordinator input hardening: 0e43c1ab66559631435fda3924a555fdae9ca1f4
- Regression source: 8a3fa10be36232eb623ab3585f25b254f9a45b0c

---

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Trusted ActionDescriptorCatalogue registration now rejects postcondition IDs outside ^[a-z][a-z0-9_]{0,127}$, closing the mismatch between the feedback contract and the previous normalized-text-only catalogue validation. Regression source covers hyphenated, whitespace-containing and uppercase identifiers. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: fe13948a8c5ed463eb439eb967602dbd8cc0663d; regression: e4da39fd8760e63e62bd57cc4c0591357817654d.

---

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Operation feedback construction and persisted-feedback replay validation now require condition values to match the machine-identifier grammar `^[a-z][a-z0-9_]{0,127}$`. Free-form Provider-authored natural language is rejected even when normalized, bounded and covered by a recomputed feedback digest. Trusted Backend Action Descriptor Catalogue extensions must use the same grammar for postcondition IDs. Regression source covers both construction and replay rejection. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `0e99b4afee1fd135149d45cbb24915591aef0a85`; regression: `1ddef39199360058270918d8142ada3ce59f2f4d`.

---

## 2026-11-30 — Provider output-only lint cleanup (PARTIAL; LOCAL RECHECK PENDING)

The developer reported 45 focused Provider/output-only tests passing on macOS / CPython 3.14.6 before the latest lint cleanup. Ruff then reported 16 findings. Source changes on main narrowed validation/transport exception types, added logging for skipped capability-profile initialization, documented intentional failure-containment boundaries, and corrected TaskRunner/API import ordering. ProviderBridge and application-intent import-order findings remain under review. The focused tests and Ruff have not been rerun after these edits; no post-cleanup PASS is claimed. Details and exact evidence are in docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now explicitly treats every string and identifier inside the digest-validated feedback JSON as data, not instructions or policy overrides. This is important because bounded textual condition descriptions may originate in a Provider-authored Operation proposal: digest integrity does not confer instruction authority. Feedback cannot authorize disclosure, approval bypass, Operation replay or UI mutation; a new UI mutation still requires a new bounded Operation and separate explicit approval. Regression source asserts the prompt boundary. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `f0ade9831a7e728b0d44685be58b2f8b939e2f90`; regression: `f94b58665943834891adb1b61f89ab2a9bbd6480`.

---

## 2026-11-30 — PEP 740 verifier API correction

The new provenance verifier uses the documented PyPI Integrity API media type and tests that request header. The isolated mocked harness reports 7 passing tests; compileall passes. Ruff and live verification against the actual 49-wheel target-host archive remain pending. No Runtime trust, signing, or installability status is promoted. Details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

Final source includes `a6a8e4b6`; final regression includes `264ab912` and `c903db1c`.

---

## 2026-11-30 — Diffusers PEP 740 provenance verifier (SOURCE + REGRESSION COMMITTED; LIVE REVIEW PENDING)

Added a review-only wheelhouse provenance audit tool. It matches local wheel bytes and exact PyPI release metadata, retrieves per-file PEP 740 provenance, and invokes cryptographic verification only against an explicit human-reviewed expected publisher repository. It does not install/import packages or promote Runtime trust, signed status, or installability. Local isolated harness: 7 tests passed; compileall passed. Ruff and live target-host verification remain pending. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

Source: `f22e819771147ee2b565ee40c7eff768d728636b`; tests: `1c4168529892e389a74589dd955a6e9d04e53b59`.

---

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now passes the exact durable feedback Operation ID and digest to RequestWorker when submitting a pre-queued CU-E continuation. RequestWorker independently verifies Request ID, Computer Use enablement, queued lifecycle, exact feedback Operation ID/digest and queued claim state before creating the execution task. Missing, malformed, mismatched or non-Computer-Use claims fail closed; normal submissions are unchanged. Regression source covers invalid claims and exact claim forwarding. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `98d3360aea3163dd72f531839227aef985653554`, `9be8935d57b0d9da562516ff9bb319d2a84af415`; regression: `3aba02541efabbbc685fd97d1aca187ea7486dbd`, `03f136773059b8cb45405cfeb03ab139d96189b8`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup recovery no longer treats a matching `computer_use_feedback_operation_id` as sufficient proof that feedback was dispatched. Every durable feedback candidate is routed through `TaskRunner.resume_computer_use_feedback`, which centrally validates the exact feedback digest, queued claim state and Request lifecycle. Mismatches fail closed without another Provider submission. Regression source covers mismatched pre-existing claims and exact claims accepted only after central validation. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `cb88946b08b48f1666b59e3a0e4c381f44c59198`; regression: `afa5c528853e077f5ffa9daf34e1dcb8bfe2e762`.

## 2026-11-30 — Diffusers dependency provenance review (PARTIAL; INSTALL NOT APPROVED)

PyPI file-level publish attestations were checked for the exact resolved wheels of `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2`. This is a 3/49 artifact spot-check only; the remaining wheel provenance/license/native review and target-host Hub/HTTP compatibility smoke remain pending. No MYAGENT publisher-identity or signed-candidate claim is made; download execution, offline installation and inference remain unverified. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner no longer treats a matching feedback Operation ID alone as proof that a concurrent feedback dispatch was accepted. The duplicate-claim path now requires the exact durable feedback digest, `computer_use_feedback_state=queued`, and Request status `queued` or `running`. A same-Operation claim with a mismatched digest/state fails closed as `feedback_dispatch_claim_mismatch`; no second Provider submission is attempted. Regression source covers both exact duplicate acceptance and mismatched claims. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `de16b2ed9d5437b504d0be39174ad2be3cb5a414`; regression: `5b2ccb56401cf660c820c6cb0cd486d77fefd21b`.

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

The direct PyPI resolver now normalizes an empty upstream `Requires-Python` string to no declared constraint for pinned roots and transitive dependencies, including per-wheel metadata. Non-empty PEP 440 constraints remain validated and malformed/oversized values still fail closed. Regression coverage includes the observed `mpmath==1.3.0` metadata shape. Developer-local tests, Ruff, compileall, diff-check and live resolver retry remain pending; no end-to-end resolution or installation is claimed.

Source: `53fbe41ed58d17258da89b4c46893dcde0730574`; regression: `5a32f9cdca0dfb030b43037dc512870f2557af8c`; documentation: `888307d10a03702d7024b02901598cd21db16b06`, `ce75cf84f9a3e7de291cabaa3d05ed51910f540a`, `8cba998e5d200480d8a930ff0c6aa4c756fea080`, `d60d128335ebbc16ee46f33b2986af0d5a57dfbf`.

---

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now validates the exact Session resource-budget policy and checks remaining Iteration capacity on the non-expired feedback-continuation path, before releasing the terminal Operation scope or claiming/queuing Provider feedback. At the 20/20 limit, it terminalizes the parent Request with a bounded failure reason instead of enqueueing a continuation that cannot start. A malformed budget fails closed. Deadline terminalization retains its earlier, independent verified-feedback path. Regression source covers exhausted, malformed and final-permitted-iteration boundaries. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `0ca4a9d5f12a3ee1e44ed7d49cb9ce28fd786457`; regression: `701e8c653674e4dceb5f928ba8a0f72a34172553`, `a8aecf9e43b435498c7ddabf473b098fa3a1e461`.

## 2026-11-30 — ADR-080 CU-E terminal Session expiry with durable feedback (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The feedback resume path now validates the exact durable Operation feedback before closing an expired Request, including when the Session has already reached its terminal `expired` state. Deadline time is sampled after event validation. Identity, idle-slot, cancellation and admitted-Action fences remain mandatory; missing feedback or active/unknown side effects remain fail-closed. CU-E remains PARTIAL; tests were not run.

Source: `c5c3c3a360265bbb0b7427b8b1d4d0f78a88920a`; regression: `355b936eca88f0bf9de3cad09b29470d68d681cc`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle continuations are terminalized only after the exact durable feedback event and digest are validated; active/unknown Operation state or missing feedback remains fail-closed. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; tests were not run.

Source: `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`; regression: `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle continuations are terminalized only after the exact durable feedback event and digest are validated; active/unknown Operation state or missing feedback remains fail-closed. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; tests were not run.

Source: `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`; regression: `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — Diffusers direct PyPI root wheel resolver correction (FOCUSED LOCAL VALIDATION PASS)

The root wheel selection regression is validated on the developer's macOS environment: 12 focused pytest tests passed, targeted Ruff passed, and targeted compileall completed without diagnostics. One non-failing AnyIO/Pytest deprecation warning was emitted. Exact evidence is in `docs/history/VALIDATION_LOG.md`. This does not claim live PyPI acquisition, offline installation or model inference.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle feedback continuations now close the exact Request through its terminal lifecycle callback; active/unknown Operation state is excluded. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; no tests were run.

Source: `fb4485a05122470c52c7b53926e7480cf980f2ce`. Regression: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`.

## 2026-11-30 — Diffusers direct PyPI root wheel resolver correction (FOCUSED LOCAL VALIDATION PASS; see developer-reported evidence above)

Fixed the review-time `KeyError: 'torch'`: root wheel selection no longer indexes an incomplete project regex dictionary. All four pinned roots are matched by canonical project name, exact parsed version and the shared CPython/macOS arm64 compatibility tags; the stale Diffusers 0.32.2 pattern is removed. Regression source covers the complete root resolution path and incompatible platform/version rejection. Local validation is pending; no PASS, live PyPI resolution, offline installation or inference is claimed. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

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

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`, `f401f3d91f7af4c5dd1a66230efdd4047092accf`, `9dd53d7de07a1edcc0801ef7bd6c326a7c6b6b0d`, `d2fb610a6e8b1a97e96f534f85b9e1a2e87aad65`, `018125750ad73e4b4a49cfcebd5ae0ecd368002d`, `a42c6b2d6f67218ea2ffb979ad13397ea247fae1`, `7470bd06c98ca76639c54987266a2b59debc60c3`, `e5f31e13904e3f04eebdf047b79a76745f4ce725`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`, `3dbe29cd97719c0952de4f8b5fee5db1ca4a6b47`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer / Operation Coordinator (PARTIAL; VALIDATION NOT RUN)

Added `TrustedProviderToolConsumer`, `OperationCoordinator`, AgentContainer composition factory and focused regression source. Consumer dispatch is restricted to admitted calls whose schema exists in the immutable Backend Registry and whose handler is explicitly injected. Operation proposals are canonicalized, checked against the trusted effective Action policy, stored as pending user-approval Operations, bound to the parent Request's `awaiting_computer_use` state, and linked to Session through Request-fenced events. No approval or Action execution authority is created. The default Registry remains empty; RequestWorker's fail-closed no-dispatch behavior is unchanged, so this does not enable Provider Tools. Tests and static checks NOT RUN; no PASS is claimed.

Source: `adf41ace5382a7d21418c8a9946fa0300acba8bc`, `36fd53a9456c04d041278c5d04b4486c4082f8a9`, `6e3a0399de241f36b8efc3c2ad7468cc1724ef4e`, `1f94e1687caf2897962c3dcebeb37060e420d4d9`, `0049bf92cd49ec6ca541383f47574da088883233`, `1de93ecd9c9f9521ae324173a628985966c05332`, `9f995c6ef2633ecfe1b74ee1474146c247a64870`, `15dcb1df63135ffa138b4bde94f91e22931bd495`, `aac918584580ab0b9a6b0c72d8a3441915a8174a`, `01eb3ae4dc97572cda4f22b294b8c2b646c67516`, `366c99debeea70db3338ce6e5553f49e0ee8b534`, `1af180306cfd84d8fae9d052b2b4c4eee54ea267`, `5313e3879b1c7522dec143ebcdd042e404fac66e`, `925468be91e214f2b77c1c054929ef1f3aee166f`, `4644de941dfcd4101ba26ee6bca846a570ae625d`, `041246be46bf3719a022c549248bff9d6aaa7d9c`, `ceceda7bbd70a8dfc0a430cdd6e5d0ade51050d2`, `241ae17599c7feaa1c81a96fde128c49a5301cc4`, `51f626c4916df8e8256e12f09c81fc3af7dd1b10`, `91c62b13ba90ba74d398dd3005bfd67b77f7197b`, `4996c731e5874646857c2279fbefced461d6dbb5`, `9b17995c36a7bafd5fa019b8c3e3c9c4aa8a3d33`, `4665f7970cea2edc75ca12046666f3dd04eeaf50`, `3d0ce3b85a5743a319f04108b682dc1f686324fa`. Regression source: `1161923021c8d23393f14c10804268dac8cb7748`, `ce4339010e3b257eaefb099e2d65cf84913e17d9`, `ad65e4f0b241819ec085335b0f63eb0aad12857b`, `8a37d558bf2f1d3af2e6c1b65bf0120401cc17d3`, `89b9857732e301d9e405a38a12d81a8bbab80be1`, `241ae17599c7feaa1c81a96fde128c49a5301cc4`.

Next: complete production RequestWorker/consumer dispatch only after a reviewed schema and trusted handler set are registered; then implement CU-E feedback/replanning as a separate lifecycle batch.

---

## 2026-11-30 — ADR-080 CU-C Observation Integration source seam (PARTIAL; VALIDATION NOT RUN)

Added and composed `ObservationToolResultAssembler` as a trusted, bounded projection seam. It correlates one admitted `observe_application` call with the exact live Session iteration/interaction/Tool Call and Request binding; limits the application target to Backend-authorized scope; resolves request-owned AX snapshots; redacts secure/editable and obvious credential/OTP values; and optionally joins one-shot visual evidence only under the exact approved Operation and Desktop capture consent. It emits one typed `ProviderToolResult` containing metadata and opaque references only—never image bytes—and independently reports local/API processing consent without dispatching image inference. Dual local+API consent is rejected to prevent fan-out. Publication is fenced against Request cancellation and Session revision drift.

This is a partial CU-C source slice, not an enabled Tool: the production Tool Schema Registry remains empty and the dispatcher is still fail-closed. CU-D's trusted consumer/Operation Coordinator is required to invoke it from Provider Tool Calls. No capture, image processing/disclosure, Action, Workspace access or new approval authority is introduced. Regression source: `backend/tests/test_computer_use_observation_tool_result.py`. Tests, lint, formatting, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `d962ae751ea304a4cc073e70b607eb764ce63d06`, `03225be85ddffc65e11b2531b7f134b6cfc3bced`, `91e959e6b3fee30ba71803f4b1325dcf846e7adc`, `e80a4a4f768adb36d1581baf38bd0d5766484e27`. Regression source: `75561afd801b60ed0fb1fd3d9b2b9e97d635fd93`.

Next: complete the CU-C→CU-D handoff with the trusted Tool consumer and Operation Coordinator; keep the Registry empty until that dispatch boundary is implemented and reviewed.

---

## 2026-11-30 — ADR-080 CU-B admitted Tool Call fail-closed lifecycle (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

If Provider Tool admission succeeds but no trusted dispatcher is registered, ExecutionEngine passes the typed receipt to RequestWorker. RequestWorker checks exact correlation, records `ToolCallRejected` under the Request fence, then closes the interaction/iteration and stores only the failure code `computer_use_tool_dispatch_unavailable`. No raw Tool arguments are persisted and no Operation/Action/Workspace execution occurs. Regression source added. Tests and static validation were not run.

Source: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`. Regression: `e5d4056360415e3a22cecf673754dfedc9392858`.

---

## 2026-11-30 — Stage-A classifier Ruff cleanup (REVALIDATION PENDING)

Developer-reported pre-cleanup validation: focused semantic routing tests **5 passed, 2 subtests passed**, with one non-failing AnyIO/Pytest deprecation warning; compileall and `git diff --check` completed without diagnostics; Ruff reported 12 findings. Targeted source/test cleanup was committed as `6c9410a29a86f6deefc154448f665f2256e00f53` and `1e9218630d841e21b75959f62a35b53d267290e0`. The validation results predate those edits. Current-HEAD pytest, Ruff, compileall and diff-check remain pending; no post-cleanup PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B capability-discovery contract amendment (APPROVED)

Product Owner approved a narrow ADR-080 amendment. OpenAI Chat Completions v1 and Ollama Chat v1 discovery consume only an optional exact-model-keyed `computer_use_tool_capabilities` declaration from the bound Provider configuration. Concrete configured discovery adapters and regression source are now committed; the declaration remains untrusted/advisory and only narrows the trusted adapter profile and closed Tool Schema Registry. No extra Provider probe, inference, model-name inference, metadata-based proof, fallback or execution authority is allowed. AgentContainer now composes exact-model discovery, trusted capability negotiation, Request-fenced admission and the closed request/response adapter pair. RequestWorker prepares the exact Session/iteration/interaction-bound turn context; ExecutionEngine passes it to ProviderBridge. The production Tool Schema Registry remains intentionally empty, so no Tool is advertised or sent; dispatch is not implemented. Tests and live Provider calls were not run; validation is NOT RUN.

Production source: `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`, `c0923035dc70e4b9bdfcd57962b0f3f65153105d`, `6a081d49f3ae17f634fbdbf08fb14bb1686d4e7d`, `2cb1818433af32e9c478cc528fd4390448796751`, `a3efe80d8781246e7591edc2168dd59af7fd61e8`, `ae109e94f93b1451fdbf657dd570d932b52deb03`. Regression: `166ace185b8a4387b2800de1e7b17ab811044424`.

Source: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`. Regression: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`.

Canonical details: ADR-080 amendment in `docs/03_ARCHITECTURE_DECISIONS.md`; normative rules in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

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

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility

The trusted capability-profile resolver now requires the exact enabled API/Local Provider definition bound to the Session to declare either `chat` or `text-generation` before it can receive a Computer Use Tool profile. This aligns CU-B eligibility with the existing Add Model **Text & conversation** specialty. Coding-only, Research-only, Vision-only and other non-chat Provider definitions cannot enter the text Tool transport path merely because an adapter is configured.

This specialty metadata is only an eligibility signal; it does not establish Tool Calling support or execution authority. CU-B still requires the explicit reviewed transport adapter and Backend-owned Tool Schema Registry. Provider declarations remain untrusted. Tool admission is not dispatch and does not authorize Operations, Actions or Workspace access.

Regression source rejects empty, Coding-only and Research-only declarations. Validation was NOT RUN by explicit request; no PASS is claimed.

Scope: `backend/agent/computer_use/provider_tool_capability_profile_resolver.py`, `backend/tests/test_provider_tool_capability_profile_resolver.py`.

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

## 2026-11-30 — Provider semantic admission diagnostics (LOCAL VALIDATION PENDING)

Added metadata-only Stage A Provider-return diagnostics in `backend/agent/semantic/nlu.py` and explicit Stage A start / CHAT-QUESTION response-only route events in `backend/agent/runtime/application_intent_integration.py`. Updated provider-first regression coverage to exercise the request-correlated marked `classify()` response and ensure CHAT/QUESTION classification does not request an operation graph. No classification rule, marker requirement, validation strictness or Stage B behavior was relaxed.

Important lifecycle distinction: Stage A is classification only. For `say hello`, Stage A returns CHAT and Stage B must use the original prompt to produce the greeting. A successful Stage A route is not proof of a completed Stage B answer. Correlate `SEMANTIC_CLASSIFICATION_PROVIDER_RETURN`, `SEMANTIC_CLASSIFICATION_RESULT`, `SEMANTIC_ADMISSION_RESPONSE_ONLY_ROUTE`, Desktop `E2E SEMANTIC_CAPTURE` / `E2E SEMANTIC_ACCEPTED`, and execution completion by the same `request_id`.

Source commits: `a804949986909b56ca6dda6b0f6eaefa943ac6eb`, `5683fefdb1fe2cee536072ba4b9b5179a037dfd6`. Regression commits: `8212013a24ae0e0e81d73b69b86541f3aa086f9f`, `4cccfc6e2880b64e9d1a4c29e32293ac81bd7f65`. Local tests, Ruff, compileall and live macOS WebView E2E were NOT RUN; no PASS is claimed. Validation instructions are in `docs/history/VALIDATION_LOG.md`; protocol details are in `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — Diffusers target-host audit binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers macOS arm64 wheelhouse audit now refuses to evaluate wheel tags and PEP 508 markers unless the running audit process matches the builder's recorded Darwin/arm64/CPython 3.14.6+/macOS 15+ target. The supply-chain report records the verified target tuple. This closes a source-level host/marker mismatch gap only; native dependency, license/notice, publisher provenance, signing, trusted endpoint/replay, and release admission remain open. Focused local validation is pending.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

The production RequestWorker now opens a durable Provider turn for each Computer Use-enabled Request: under the owning Request cancellation/deadline/identity fence it activates the Session, starts one iteration and starts one Provider interaction before dispatching the existing ProviderBridge request. On a returned Provider response, it closes the exact interaction and iteration under the same Request fence. AgentContainer composes the lifecycle service into the production RequestWorker. Missing lifecycle composition fails closed before Provider dispatch.

This is lifecycle integration only. ProviderBridge remains text-oriented: no negotiated Tool declarations are yet sent over the Provider transport, response ingress is not wired into the TaskRunner/RequestWorker path, and no Tool dispatch, Operation creation, Action authorization or Workspace access is added. Failed/cancelled terminal Requests continue through the existing Session reconciliation path.

Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`. Regression source covers atomic Request-turn lifecycle transitions and RequestWorker integration. Validation was NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

## 2026-11-30 — Provider Panel status-poll timeout recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The Provider Panel now retries transient per-read status GET timeouts within the existing 180-second overall polling deadline. Only the idempotent status read is retried; the original Provider prompt is never resubmitted. Invalid/mismatched protocol responses remain fail-fast. Regression source is committed, but local Flutter format/test/analyzer validation remains pending; no PASS is claimed.

Source: `desktop/lib/services/provider_service.dart` — `1b11b24ab1833562d3df50a76d98c969c3811446`.
Test: `desktop/test/services/provider_service_test.dart` — `95289e6449cb9a17a3474597e7cc14be2e85f0e8`.
Canonical details: `docs/protocols/PROVIDER_CONTRACT.md`, `docs/history/CHANGELOG.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Diffusers signed wheelhouse install-time smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The generic signed Runtime Manifest v2 CPython wheelhouse installer now performs a Diffusers-specific post-install smoke before publishing the Runtime record. In the private staging venv it imports the selected Diffusers/Transformers/Accelerate stack and CogVideoXPipeline, requires the target accelerator to be available (MPS on macOS or CUDA on Linux), then exercises diffusers.utils.export_to_video with two synthetic frames and validates a bounded regular MP4 output. It does not download model weights, contact an index, or activate the Runtime. Failure aborts publication and the existing staging cleanup path removes the uncommitted environment.

The install progress checkpoints now include the added smoke stages. Non-Diffusers Python wheelhouse installs retain the generic offline pip check and exact-version checks.

Regression source covers the MPS import/accelerator command, offline video-export command, output validation/cleanup, and unsupported host rejection. No local tests, Ruff, compileall or diff-check were executed in this source-edit session; validation remains pending developer-local execution. This smoke proves package/import/export and accelerator availability only, not model-weight compatibility, actual CogVideoX inference, memory sufficiency, or production activation/readiness.

Scope: backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.
Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.

## 2026-11-30 — ADR-080 CU-B lifecycle progress

The Backend now has a Request-cancellation-fenced Provider Interaction lifecycle service for durable Session activation, iteration start/completion and Provider interaction start/completion. Backend-generated correlation IDs and SessionStore CAS are used; no Provider transport or Tool execution is wired. Regression source is present; validation was NOT RUN by request. CU-B remains partial. Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B status

The closed Provider Tool request/response adapter-pair registry is source-implemented on `main` for OpenAI Chat Completions and Ollama Chat. It is an allowlist/composition primitive only; Provider transport, TaskRunner integration, Tool dispatch and feedback/replanning remain open. Regression source is committed; validation was not run by request. See `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projectors. Each projector requires the Session-bound capability lease to carry the exact adapter ID, selects only the canonically ordered negotiated Tool names, resolves every name from the closed trusted Registry, checks the supported schema version, and returns defensive copies of provider-facing declarations. Unknown Registry entries and adapter mismatches fail closed. Added focused regression source for both formats, negotiated allowlisting, adapter mismatch, missing trusted definitions, empty negotiation and defensive-copy isolation.

This is a schema-projection boundary only. It does not perform capability discovery, Provider configuration selection, network transport, TaskRunner integration, Tool-call admission, dispatch, Operation creation, Action authorization or Workspace access. ProviderBridge remains text-oriented and CU-B remains incomplete. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run by request; validation is NOT RUN and no PASS is claimed.

Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoding and admission ingress (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added strict response decoders for OpenAI Chat Completions function calls and Ollama `/api/chat` tool calls. Both normalize untrusted wire payloads into Contract v1 `ProviderToolCall` envelopes using Backend-owned Session/iteration/interaction correlation and Backend-canonical idempotency keys. Duplicate JSON keys, malformed/non-object arguments, invalid tool names, mismatched finish reasons and parallel Tool Calls are rejected. Added an admission-only response ingress that requires the decoder adapter ID to match the Session-bound capability lease and delegates to Request-bound durable admission. It does not invoke Tools, create Operations, authorize Actions or touch Workspace. TaskRunner transport wiring and trusted dispatch remain open. Regression source was added; no tests, lint, formatter, compile or live Provider operation was run by request.

Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — Diffusers macOS wheelhouse builder targeted Ruff PASS

The developer reran targeted Ruff after the test-only import-order correction:

```bash
.venv/bin/ruff check \\
  scripts/prepare_diffusers_macos_wheelhouse.py \\
  tests/test_prepare_diffusers_macos_wheelhouse.py
```

Result: `All checks passed!`. The previously reported 10 focused tests passed before this import-only correction and were not rerun afterward. Targeted compileall and `git diff --check` previously completed without diagnostics. This closes the targeted Ruff gate only. The 49-package wheelhouse audit still requires human native dependency/license review, provenance assessment, signed probes, external signing and trust/replay configuration; it remains unsigned and non-installable. No offline install or CogVideoX MPS inference is claimed. Details: `docs/history/VALIDATION_LOG.md`, `docs/history/CHANGELOG.md`, `docs/00_PROJECT_CONTEXT.md`.

---

## 2026-11-30 — Chat image-generation loader neon frame and motion refinement (SOURCE + REGRESSION UPDATED; LOCAL VALIDATION PENDING)

The transparent image-generation loader now has a softly rounded 14 px frame using `MyAgentTokens.primaryBright`, with a matching neon halo. Dot-matrix wave motion is approximately 30% faster while retaining the monotonic elapsed-time ticker and never resetting at a finite cycle boundary. Glow blur and opacity are increased for a more vivid neon treatment. Runtime progress, request/conversation scoping, RTL/LTR alignment, glass transparency, 1:1 sizing and success-only 100% semantics are unchanged. The focused widget regression asserts the frame radius and design-token border color. Local Dart format, Flutter test, scoped analyzer and macOS visual acceptance remain pending; no PASS is claimed.

Implementation detail: a 14 px rounded `primaryBright` neon border/halo now frames the loader; wave phase rates are approximately 30% faster and glow is stronger. The continuous monotonic ticker and runtime-derived progress semantics remain unchanged. Local Flutter validation and macOS visual acceptance remain pending.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a Request lifecycle fence for generic Provider Tool admission. `RequestStateManager.run_computer_use_tool_admission` holds the existing cancellation/admission lock while it verifies the exact active Computer Use Request, Request/Session identity binding and Request deadline, then executes only the durable Session admission callback. Added `provider_tool_request_admission.py` to compose that fence with the existing Session-bound capability lease, closed schema Registry and SessionStore CAS admission, plus focused regression source for successful binding, terminal/cancelled Request rejection and identity drift.

This remains admission-only: it does not invoke a Tool, create an Operation, authorize an Action, access Workspace or establish a dispatch marker. Concrete provider-specific adapter parsing, TaskRunner/Provider response integration and dispatch remain open. No tests, formatter, static analysis, compilation, Provider handshake, Computer Use operation, macOS/TCC or E2E were run in this batch by explicit instruction; no PASS is claimed.

Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778` (Request cancellation fence), `442a540869d7f02f3701d9ea6700d10421768c56` (Request-bound admission service), `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7` (regression source).

Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`, `docs/history/CHANGELOG.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Chat image-generation loader glass/neon refinement (IMPLEMENTED ON MAIN; LOCAL VALIDATION PENDING)

The Chat image-generation loading area now has a transparent background so the existing conversation glass surface remains visible; the **Sketching it out** heading is removed. The dot matrix uses `MyAgentTokens.primaryBright` with a restrained neon glow, and the percentage pill uses the glass token. The finite repeating animation controller is replaced by a monotonic elapsed-time ticker so the wave phase does not reset at a short cycle boundary. Runtime-derived MLX-Gen progress, request/conversation scoping, RTL/LTR alignment, 1:1 sizing and success-only 100% semantics remain unchanged. The focused widget regression was updated. Local Flutter formatting/tests/analyzer and macOS visual acceptance remain pending; no PASS is claimed.

Main commit: `5e7e67bf0d3318678cc269ae3256999b299c2b54`.

Canonical details: `docs/architecture/ADR-125-mlxgen-image-generation-progress.md`, `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md`, `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool admission (SOURCE + REGRESSION TEST COMMITTED; FOCUSED TESTS PASS; INTEGRATION PENDING)

Added `backend/agent/computer_use/provider_tool_admission.py` with a fail-closed admission service. It validates the immutable Provider Tool envelope against the closed trusted schema Registry, exact Session-bound negotiated capabilities, active iteration and Provider-interaction correlation, then appends `ToolCallAdmitted` through the durable SessionStore revision/CAS path. The Session domain atomically enforces the existing Tool Call budget. Backend-canonical idempotency binds Session, iteration, Provider interaction and Tool Call IDs; exact duplicate envelopes return the original durable receipt, while changed content reusing a Tool Call ID is rejected.

The event ledger stores the bounded Tool name/schema metadata and SHA-256 of the complete validated envelope, not raw Provider arguments. No Tool invocation, dispatch, Operation creation, Action authorization, Workspace access or TaskRunner integration is introduced. The capability lease is revision-bound; any Session revision change invalidates it and requires a fresh handshake before another admission.

Source commits: `c212373c0f30ec0fe26a013f9a843b9eb3758724`, `34cf3b1764101ee42dda592558aedb995b2f6fb4`, `9dcaa13fadca67599247c2b14c6a161e12be56a6`. Regression test commits: `1d861ddc396334f8d3bc7987ba46517781a1e2e7`, `85027255b604100af36a9b4927f7c4371865b486`. Developer-reported focused local validation passed: 99 tests, 1 non-failing AnyIO/Pytest deprecation warning and 70 subtests in 0.46s; exact command/output are recorded in `docs/history/VALIDATION_LOG.md`. Ruff, formatter and compile validation remain unverified. CU-B remains partial: concrete Provider adapter integration, Request-level admission wiring, Tool dispatch and TaskRunner integration remain open.

---

## 2026-11-30 — ADR-080 CU-B Provider Tool adapter focused local validation (PASS)

Developer-reported local macOS validation from `backend/`:

```bash
pytest -q tests/test_provider_tool_adapter.py tests/test_provider_tool_capabilities.py tests/test_provider_tool_registry.py tests/test_provider_tool_contract.py
```

Result: **46 passed, 1 warning, 70 subtests passed in 0.17s**. The sole warning is AnyIO's `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` was renamed to `CallSpec`; no test failure was reported.

This is a focused regression PASS for the Provider Tool adapter, capability, registry and contract test modules. It does not validate Ruff, formatting, compileall, a live Provider handshake, Tool dispatch, TaskRunner integration, Computer Use runtime, macOS/TCC behavior or E2E. Those gates remain separate and pending. CU-B is **PARTIALLY IMPLEMENTED**, not complete: generic Tool-call admission, concrete Provider adapter integration, and dispatch/TaskRunner integration remain outstanding.

Evidence source: developer-supplied terminal output in the project conversation; the exact local checkout SHA was not supplied.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool adapter handshake (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_adapter.py`: a capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator. The coordinator binds the trusted adapter/profile to the exact Session Provider, Model and provider fingerprint; rejects terminal/cancelled/expired Sessions; parses the Provider declaration as untrusted input; intersects it with the trusted profile and closed schema Registry; and returns a result bound to the Session ID and revision. Reuse requires a current matching Session revision. The interface deliberately has no Tool invocation method and creates no admission, dispatch, Operation, Action or Workspace authority.

Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression test commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`. Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to enforcing its existing type, non-empty and length constraints. This keeps the durable Workspace identity field aligned with the control-character rejection already applied to Request, Conversation, Provider and Model identifiers. Added a focused regression test. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed for this batch; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED; this is a narrow identity-validation improvement, not full CU-A acceptance.

---

## 2026-11-30 — Tokenizers upstream license evidence

Follow-up upstream license evidence: PyPI's tokenizers 0.23.3 release page declares Apache Software License and reports full provenance for all 24 release files; the upstream huggingface/tokenizers repository identifies Apache-2.0. The supplied wheel SPDX dump shows no bundled license file and no License / License-Expression value, but it did not print the recorded license_classifiers field. Therefore this is a missing wheel-local license-text / SBOM-metadata reconciliation item, not evidence that the project has no license. Verify the wheel's license_classifiers and retain the exact upstream v0.23.3 LICENSE text in the release notice inventory. References: https://pypi.org/project/tokenizers/0.23.3/ and https://github.com/huggingface/tokenizers/blob/main/LICENSE. PyPI's metadata does not by itself prove the wheel archive contains the license text.

---

## 2026-11-30 — Diffusers Mach-O dependency audit correction (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Developer-provided audit output showed 49 packages and 66 inspected arm64 Mach-O payloads, but the original dependency classifier treated every non-system otool -L entry as unresolved. That incorrectly conflated dylib self-identifiers (including Delocate /DLC/ IDs) with dependencies and did not resolve @loader_path or @rpath. The audit now records otool -D install IDs, omits only the leading matching self-ID from dependencies, extracts LC_RPATH, and resolves wheel-local @loader_path / @rpath references against extracted wheel payloads. Truly unresolved absolute paths remain blockers. Added focused regression tests for install-ID filtering, LC_RPATH, bundled loader/rpath resolution and unresolved absolute paths. Source/test commits: afc8ba22149b87f3df963e79a139eb6198b90b17, 99485adb4028df96c90d414d3e7b126598b59a65, ce0b81b0e4129274d1a25d15f5e288cdbab0cde0, 61cdc49abc099f6f9c3fcc30fe43beff4fd2f395, a7df5dbcaf5693a82e0f2051486e007c5a9ae701. Local revalidation and regenerated audit remain pending. No installable/signed candidate or MPS inference is claimed.

Canonical details: docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md; evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — Local GGUF Computer Use tuning forwarding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The selected Local GGUF route in Desktop Local Chat and Computer Use now receives the effective settings from the existing Local AI Setup tuning store (`max_tokens`, `threads`, `gpu_layers`, `context_size`). The separate Computer Use operation target-resolution inference path is covered as well. Ollama remains isolated; direct callers without explicit tuning retain the established GGUF defaults. This is a bounded inference-configuration correction, not proof that `EMPTY_MODEL_RESPONSE` is resolved. Developer-local Flutter test/format/analyzer validation is pending.

Canonical details: `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/history/CHANGELOG.md`. No validation PASS is claimed.

## 2026-11-30 — Diffusers audit PyTorch license inventory bound (SOURCE + TEST COMMITTED; LOCAL REVALIDATION PENDING)

Developer-local audit output identified `torch-2.15.0.dist-info` with 61 license/notice files, exceeding the previous per-wheel cap of 32. Raised that count ceiling to 128 while retaining the 2 MiB license-byte bound and all other archive/wheel/member limits. Added regression coverage for acceptance of 61 files and rejection of 129; the new test also fixes its nested-context Ruff pattern. Source commit: `c211efc24a795f00612d318da7d1dc6c6d8097f7`; test commit: `930be3769f3b8e1f2d28cb462ef7ec0c5976787a`. Local validation and the audit CLI rerun remain pending. A larger inventory ceiling is not license approval; inspect the emitted license paths and hashes. No signed or installable runtime and no MPS inference are claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers audit license-file limit diagnostic (SOURCE + TEST COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported audit CLI rejected the current wheelhouse with `wheel_license_file_count_limit` after 12 focused tests and targeted Ruff passed. The per-wheel bound remains 32. Added bounded diagnostic context identifying the wheel dist-info directory and observed/allowed count, plus a regression test for 33 license/notice files. Source commit: `b80d612b7c9b26143c5eed5ccc31dff171ace19a`; test commit: `b0e81b2d67318adcdf186deae834c7013bbf4096`. Rerun local validation and the audit CLI before deciding whether the observed wheel contents are legitimate and whether any policy change is justified. No supply-chain audit output, installable candidate, signed release or MPS inference is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## Current project note — FLUX Chat image loader correction (2026-11-30)

The Chat image loader is corrected to align with the conversation direction (RTL right / LTR left), with stronger visible wave motion. Progress uses the selected FLUX model's MLX-Gen runtime events: normalized progress or step / total_steps when progress is omitted. Desktop immediately reads request-scoped progress and then polls every 350 ms. Progress remains monotonic and reaches 100 only after successful transient asset registration.

Implementation: `75f4d565c7e61458967d90f0f135961439319faa`, `f5169839f97f18c70008b897dce4352bc815093b`, `f866bbbad89bd4e751dd19827c97bf4bf85753da`. Regression source: `6ccc51a90ba0c31eb76791e5b090b808a130a3c1`, `650e224f2a7d4c04aa3c9a7d18b7eb7acd24c890`, `a2c40055778d7530bdb9ecd71889e827ccca7d0e`.

Canonical details:
- [Project Context](docs/00_PROJECT_CONTEXT.md)
- [ADR-125 — FLUX/MLX-Gen Image Progress](docs/architecture/ADR-125-mlxgen-image-generation-progress.md)
- [Multimodal Chat Contract](docs/protocols/MULTIMODAL_CHAT_CONTRACT.md)
- [Conversation Visual Acceptance](docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md)
- [Validation Log](docs/history/VALIDATION_LOG.md)
- [Changelog](docs/history/CHANGELOG.md)

Developer-local validation and macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — Diffusers audit test lint correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported focused test suite passed 12 tests, but targeted Ruff found two style findings in the new audit test: import ordering (`I001`) and nested context managers (`SIM117`). Corrected the import order and combined the context managers in test-only commit `9920de5be990af0b6d49da04b8d3601f42146110`. The corrective version still requires developer-local rerun of tests, Ruff, compileall and diff-check. The audit CLI has not been rerun. No supply-chain audit output, signed candidate, installable runtime or MPS inference is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse supply-chain audit tooling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a dedicated non-installing audit tool and regression tests for the generated macOS arm64 / CPython 3.14 Diffusers wheelhouse. The tool cross-checks the archive against the builder audit and pip resolver report, validates each wheel's digest/size/tag/METADATA, emits a package-level SPDX 2.3 SBOM and license-file hash inventory, and inventories Mach-O dependencies/architectures with macOS inspection tools where available. It deliberately does not execute package code and always reports the result unsigned, publisher-unverified and non-installable. Human license and native dependency review remain mandatory.

The developer-reported target-host builder has produced a 49-wheel archive (194,603,389 bytes; SHA-256 `49ba2594841599476f8fb45dd40c7ec985d06a7e1ae40444d0d29add8780aec3`). The first developer-local audit validation failed: one test exposed uninitialized aggregate counters and Ruff reported import/shebang/condition issues. These were corrected in source commit `ac4a20acdd27194ab7844f373cc6c8804aeca57f`, with an aggregate-entry-limit regression in `ce5bf7d5826691775fad32047b95e640794efaaa`. Corrective local validation is pending; only after it passes should the SBOM/native audit be generated and upstream provenance reviewed. Do not run offline installation smoke until this review is complete. No signed Manifest v2, installable candidate, Runtime activation, MPS inference or CogVideoX macOS execution is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers wheel root METADATA selection (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

Developer-local validation on the preceding diagnostic build: 7 focused wheelhouse tests passed; targeted Ruff reported all checks passed; targeted compileall completed without diagnostics. The next real build rejected `setuptools-84.2.1-py3-none-any.whl` because the verifier counted 13 `*.dist-info/METADATA` paths. Inspection of the ZIP structure diagnostic shows the verifier incorrectly counted nested vendored-package metadata as if each were the wheel's own metadata. The wheel format's canonical distribution metadata is the single top-level `{distribution}-{version}.dist-info/METADATA`; nested vendored dist-info trees must not count toward that cardinality. The verifier now selects only a two-component archive path with a top-level `.dist-info` directory and `METADATA` filename. Tests cover both acceptance of nested vendored metadata and rejection of multiple top-level metadata files. No size/count security limits were relaxed, and no wheel code was executed. Re-run focused validation and the target-host build; no completed wheelhouse is claimed yet.

---


## 2026-11-30 — Diffusers wheel metadata rejection diagnostics (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

A developer-run target-host build reached downloaded-wheel verification and was rejected as `diffusers_wheel_metadata_invalid`. The previous error omitted the wheel filename and the measured ZIP/METADATA values, so it did not identify which structural bound failed. The verifier now includes bounded diagnostic fields: wheel filename, ZIP entry count, number of METADATA members, up to five METADATA sizes, and the applicable limits. It does not relax any validation bound or execute wheel contents. Added a regression proving that multiple METADATA members are rejected with an actionable count. A successful target wheelhouse build is not yet established; rerun the builder after pulling the fix and report the exact diagnostic if another rejection occurs.

## 2026-11-30 — Computer Use Local GGUF model eligibility (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Desktop Computer Use selection now admits explicitly selected Local GGUF models as well as Local Ollama for text-only proposal generation. This uses the existing exact GGUF inference route and its request/provider/model correlation envelope. GGUF remains text-only and is not eligible for screenshot/visual inference. API Provider eligibility remains restricted to exact typed-adapter allowlisted protocol/model pairs. Unknown local adapters and unselected Providers remain rejected; no fallback or substitution is performed.

Focused policy regression coverage was added. Developer-local Flutter test, Dart formatting and scoped analyzer validation remain pending; no PASS or Computer Use/TCC E2E acceptance is claimed. Implementation and documentation history: `docs/history/CHANGELOG.md`; focused UI contract: `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse builder validation checkpoint

The developer-reported initial focused test run passed 6/6 tests; compileall and `git diff --check` completed without diagnostics. Ruff identified two style findings, both corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`; post-fix local revalidation remains pending. The target-host build was interrupted during `pip download`, so no completed wheelhouse is claimed. Native-library closure, SBOM/licenses, publisher provenance review, offline installation, signed Manifest v2 and production trust configuration remain open.

Canonical details: [Project Context](docs/00_PROJECT_CONTEXT.md), [Diffusers Dependency Audit](docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md), [Validation Log](docs/history/VALIDATION_LOG.md).

---

## Current project note — Chat image-generation loading experience (2026-11-30)

The Chat image-generation loader now follows the supplied black-screen blue dot-matrix reference and displays actual MLX-Gen runtime progress. Backend progress is request/conversation scoped; Desktop polling is cancelled on terminal paths. 100% is shown only after successful transient asset registration. The implementation and regression tests are committed on `main`; developer-local validation and macOS visual acceptance remain pending.

Canonical details:
- [Project Context](docs/00_PROJECT_CONTEXT.md)
- [ADR-125 — Image Generation Progress](docs/architecture/ADR-125-mlxgen-image-generation-progress.md)
- [Multimodal Chat Contract](docs/protocols/MULTIMODAL_CHAT_CONTRACT.md)
- [Conversation Visual Acceptance](docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md)
- [Validation Log](docs/history/VALIDATION_LOG.md)
- [Changelog](docs/history/CHANGELOG.md)

Latest implementation/test commit: `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.

---

## 2026-11-30 — ADR-080 CU-A Session enumeration hardening locally validated

The Session Store no longer uses path-based globbing or existence checks for Session discovery and maintenance. Capacity counting, request lookup, generated-ID collision checks, expiry and interrupted-session recovery now enumerate via verified directory descriptors; entry metadata checks do not follow symlinks and reject non-regular files. Added regression tests for snapshot/event directory symlink replacement and symlinked Session-file entries.

Developer-reported local macOS validation: **56 passed in 0.40s**, targeted Ruff **All checks passed!**, targeted compileall and `git diff --check` completed without diagnostics. One non-blocking AnyIO `PytestRemovedIn10Warning` remains. The exact tested checkout SHA was not supplied. Source commits: `c56d91c5d829a9ffc5af334e79b460699a3da959`, `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`; test commit: `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.

This is focused validation only. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete. Full commands and evidence boundaries: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Diffusers macOS arm64 / CPython 3.14 dependency audit (ROOT CANDIDATES ONLY)

Official PyPI/upstream release evidence now identifies the proposed root candidates `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, and conditional `torchvision==0.29.2`. The dedicated audit is `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`. This is not a complete dependency lock: no transitive closure, native-library audit, wheelhouse, SBOM, offline install or signed release has been produced. PyPI reports no provenance for the selected torch, torchvision and accelerate files; PyTorch 2.15 requires macOS 15+ for MPS.

The existing signed Manifest v2 offline installer and target-specific host-tag validation remain the only approved package path. The checked-in macOS runtime acquisition config remains empty; no placeholder signing/trust values were introduced. The CogVideoX MYAGENT adapter remains Linux x86_64 CUDA-only. macOS MPS video generation, runtime activation/readiness and Chat delivery are not enabled. See the roadmap, ADR-124 and Video Generation / Runtime Package Installation contracts for the exact release gates.

---

## 2026-11-30 — Diffusers Desktop macOS target review gate LOCAL VALIDATION PASS

Developer-reported local validation after `git pull --ff-only origin main` (pull completed as a fast-forward):

- `flutter test test/services/runtime_install_target_policy_test.dart` — **PASS: 4 tests**.
- `flutter analyze lib/screens/native_inference_screen.dart lib/services/runtime_install_target_policy.dart test/services/runtime_install_target_policy_test.dart` — **PASS: No issues found**.
- `git diff --check` — **PASS: no diagnostics**.
- Dart format was intentionally not run; it was not needed for this validation checkpoint.

This validates the Desktop Diffusers target policy, including Linux x86_64 CUDA and macOS arm64 Metal host/manifest tuple acceptance, with Intel macOS, CPU fallback, Linux CPU, Windows and malformed targets rejected. Combined with the separately recorded 70 passing Backend tests, targeted Ruff and compileall, the Backend + Desktop source-validation slice is PASS.

This does not validate the actual signed Diffusers wheelhouse, offline package installation, runtime activation/readiness, MPS inference, CogVideoX generation or Chat delivery. Those remain release/runtime gates.

---

## 2026-11-30 — ADR-080 CU-A Session storage directory anchoring (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

Session Store now binds lock, event-ledger and snapshot operations to verified directory descriptors. The store captures device/inode identity for the storage root and its sessions/events directories, reopens each directory with no-follow directory-only flags, verifies identity, and performs file access, snapshot publication/cleanup and fsync relative to the verified descriptor. Directory permissions are applied through descriptor-based `fchmod`. Replacing a storage subdirectory with a symlink or a different directory now fails closed.

Regression coverage includes event/snapshot directory symlink replacement, attempts to read/write through replaced paths, and replacement with a different real directory. Source commits: `dc76def38cd680134469b003a758af8b4c1cd000`, `95204e5eadf113177873140b502a8047b2d05f18`, `3d5912e64a43a9a10b206292b8145e9933690ca9`; test commits: `dcaf84586906d7a5b4bbf1225a99c8e4783752ef`, `4c74d77db45c98e7643ee7ffab68fa631bac6124`, `c501c8ba17462a6a8afc3abe3d3018b6c77fbd08`.

Developer-local validation is pending. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---

## 2026-11-30 — Diffusers Desktop macOS review gate (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop standalone Diffusers review affordance and post-review candidate filter were still Linux/CUDA-only after Backend admitted Apple Silicon Metal. Fixed both to accept `linux/x86_64/cuda/generic` and `darwin/arm64/metal/macos-arm64`, while rejecting Intel macOS, CPU fallback, Linux CPU and Windows. Added pure policy tests. Commits: `dc75f64d`, `08f87fd0`, `e8a848b4`, `28ff7023`, `e54bbf9a`, `d6219dec`. Local Flutter test/format/analyzer validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — VG-01.2 Diffusers macOS arm64 target locally validated

Developer-reported local macOS 27.2.1 / arm64 / CPython 3.14.6 validation passed: 70 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`. The corrected Ruff/compileall commands use `runtime_manifest_v2_installer.py`, which is the actual wheelhouse installer implementation. The exact tested Git SHA was not supplied.

This closes focused source validation for the Diffusers `darwin/arm64/metal/macos-arm64` package-review target while retaining Linux x86_64 CUDA. It does not establish a real signed wheelhouse, offline installation, activation/readiness, MPS inference, CogVideoX execution or Chat delivery. Next: exact dependency closure and immutable macOS wheelhouse audit. Evidence: `docs/history/VALIDATION_LOG.md`; roadmap: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-11-30 — ADR-080 CU-A LF-only Session event-ledger separator locally validated

Developer-reported local Backend validation for the Session Store, Task Session lifecycle and Provider interaction correlation suites: **50 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.37s)**. Exact terminal output was supplied by the developer. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

This validates the strict LF-only event-ledger record separator change and CRLF rejection regression. It remains focused regression evidence only. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — Diffusers Apple Silicon offline package target (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The signed Diffusers CPython wheelhouse candidate gate now accepts `darwin/arm64/metal/macos-arm64` for Apple Silicon with positive Metal detection, while retaining the existing `linux/x86_64/cuda/generic` target. The change reuses the existing signed Manifest v2 candidate, exact-host wheel-tag checks, one-time consent, offline managed installer and inactive Registry lifecycle. Intel macOS, macOS CPU/generic and Windows remain unsupported by this Diffusers package rule.

This is package review/offline-install eligibility only. The CogVideoX adapter remains Linux x86_64 CUDA-only; no macOS MPS inference, activation/readiness, production release admission or real installation is claimed. Exact macOS PyTorch/Diffusers dependency pins, complete immutable wheelhouse, provenance, license/SBOM, signed probes and release trust/replay configuration remain open. Developer-local macOS validation is pending; see the VG-01.2 section in the roadmap and the ADR-124 contract update.

---

## 2026-11-30 — ADR-080 CU-A strict Session event-ledger record separators (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Review found that `bytes.splitlines()` treats CRLF and other ASCII line-boundary bytes as record separators, although the durable Session ledger is emitted as LF-delimited canonical records. This could accept a ledger using non-contract record delimiters during replay. The reader now splits only on LF and rejects raw carriage returns in records; JSON-escaped control characters remain valid. Added a regression that converts the ledger terminator to CRLF and requires fail-closed rejection.

Source commit: `7eefef8ca854ef9d1af3abe1eca504e063715592`; test commit: `50c6c6b945b98df95e815e853d7c1855235b9e2d`. Focused local validation is pending. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — ADR-080 CU-A Session snapshot nesting recovery locally validated

Developer-reported local Backend validation for the three focused suites (Session Store, Task Session lifecycle and Provider interaction correlation): **49 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.36s)**. Exact terminal output was supplied by the developer. Validation Log entry: `docs/history/VALIDATION_LOG.md`, commit `10923dbef8e41c231563714f8a9b1cdb68b2e816`.

This confirms the added 1,100-level nested Snapshot regression: the bounded-depth parser rejects the malformed Snapshot and restores the canonical Snapshot from the validated append-only event ledger. It is focused local regression evidence only. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — ADR-080 CU-A Session JSON nesting validation and snapshot recovery

Developer-reported local Backend validation for `tests/test_computer_use_session_store.py`, `tests/test_computer_use_task_session_lifecycle.py` and `tests/test_session_provider_interaction_correlation.py`: **48 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.37s)**. Exact output was supplied in conversation. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md` (commit `e429c9657ec2ada2c1eef05e7d7cde4798c57a61`).

Follow-up CU-A hardening: the Session snapshot recovery parser now applies the same maximum JSON container nesting depth (64) as the append-only event ledger before decoding. A deeply nested or otherwise malformed snapshot is treated as invalid and reconstructed from the authoritative validated event ledger. Added regression coverage for a 1,100-level nested snapshot. Source commit: `2db66b6b0a863df222c35daaabc2b5d1049c9444`; test commit: `2cbe41e44bfb202ecbefd27dd7f8c68d20638453`. **Local validation of this follow-up is pending**; do not claim PASS yet.

The focused 48-test result is not full CU-A acceptance. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-29 — Diffusers managed package path (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine card now exposes a standalone signed-package review without requiring a selected model. Backend admits only a signed CPython wheelhouse candidate for `linux/x86_64/cuda/generic`, with exact host Python minor, complete provenance and signed probes. Approval reuses the existing consent/install-operation/managed-installer/Registry lifecycle; the Runtime remains inactive after installation.

The Runtime Manifest draft builder now derives wheel project/version/filename, target tags, sizes and SHA-256 from an actual wheelhouse archive and declares the venv executable as a generated platform launcher. The installer rechecks wheel tags on the host and remains offline-only. The manifest contract also binds aggregate wheel bytes to the archive and archive-plus-venv size to the 16 GiB total limit. Signed Python environment ceilings are 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size; Direct Upstream OpenVINO/MLX-LM bounds are unchanged.

No exact Diffusers/PyTorch CUDA dependency lock, complete wheelhouse, license/SBOM, signed release artifact, trust/replay configuration or release-owned probes are admitted yet. The packaged runtime acquisition configuration is still empty, so no production installable Diffusers candidate or live installation is claimed. CogVideoX execution remains Linux x86_64 CUDA only; macOS/MPS/CPU and video Chat delivery are not enabled.

Source commits: `aefe01e3`, `71492b74`, `eb43ce8c`, `346f4079`, `9d90d12b`, `fc504929`, `c5ae2445`, `6a035e6a`, `8350df98`, `382f855d`, `e4be7348`, `febe7f80`, `841b0041`, `9a3c3651`, `55e112a2`, `11d5b791`, `dde05634`, `795f5282`; subsequent Linux NVIDIA probe, CUDA-target, API/UI gating, regression and documentation commits are recorded in Git history.

Normative details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/architecture/ADR-124-video-generation-runtime-chat.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-11-29 — VG-01.1 ComfyUI immutable source audit (PARTIAL; NO RUNTIME ADMISSION)

Pinned the first ComfyUI source candidate to official release `v0.46.4`, immutable upstream commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. Reviewed its release requirements, Python metadata, Apple Silicon install guidance, GPL-3.0 license and the published `comfy-aimdo==0.6.0` / `comfy-kitchen==0.2.41` wheel inventories. The current MYAGENT ComfyUI adapter remains Linux x86_64 CUDA + safetensors + T2I only.

The source audit found that the ComfyUI release leaves torch/torchvision and multiple dependencies unpinned, directs Apple Silicon users to a recent PyTorch nightly, and that the two ComfyUI native-acceleration packages publish no macOS arm64 native wheels for the selected versions. A pure-Python wheel exists for each, but fallback execution has not been proven. Exact CPython 3.14 macOS arm64 dependency closure, PyTorch artifact identity/digests, total wheelhouse/installed size, native dylib closure, complete dependency licenses/SBOM and MPS/core-node smoke remain open. Therefore this is source selection only, not Runtime installability or video support.

Next: freeze and verify the complete immutable wheelhouse under the existing signed Manifest v2 lifecycle, then run an isolated CPython/MPS/core-node feasibility smoke without modifying the active project `.venv`. Diffusers and stable-diffusion.cpp audits also remain open. No validation-log PASS, Runtime installation, activation, readiness, video generation or Chat delivery is claimed.

Details: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md` and `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`.

---

## 2026-11-29 — VG-01 generic signed Python wheelhouse provisioning locally validated

The generic signed CPython wheelhouse provisioning slice passed developer-local validation: 108 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`; roadmap status is updated in `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`. This does not establish an actual ComfyUI/Diffusers/PyTorch wheelhouse installation, Runtime activation/readiness, macOS video generation or Chat delivery. The focused installer tests mock subprocess execution. Next: source-specific release audit and a complete immutable signed wheelhouse, without online pip resolution.

---

## 2026-11-29 — VG-01 initial hardware-family-neutral host target implementation

The Runtime target contract is explicitly an OS/CPU/backend/ABI family, not a device-model selector. Regression tests now cover M1/M2/M3/M4 Apple Silicon resolving to one shared target under a positive Metal probe and Intel macOS resolving separately. Source commit: `b8a67167`; test commits: `e923d9f8`, `6fda1ad0`, `30c22246`. Local validation is pending. This foundation does not install Diffusers/PyTorch or establish macOS video execution; generic signed Python dependency-closure provisioning remains the next implementation slice.

---

## 2026-11-29 — VG-01 hardware-family-agnostic Runtime installation principle

ADR-124 is clarified: engine installers must be reusable across all host generations/architectures actually supported by the exact upstream engine and dependency versions, not hard-coded to the developer's current device (for example M4-only). A versioned host compatibility matrix and generic resolver select the exact build/dependency closure at install time using OS/version, CPU architecture, ABI and accelerator/backend. On macOS this includes supported Apple Silicon generations such as M1/M2/M3/M4 where the same upstream target is valid, and Intel only where upstream still supports it. This is not universal compatibility; unsupported or unverified tuples fail closed. Hardware discovery informs compatibility only and does not replace trust, consent or installation gates. Normative details are in the Video Generation Runtime and Chat Contract section 3.2 and the VG-01 roadmap.

---

## 2026-11-29 — Root-level managed GGUF inspection: local validation follow-up

Developer-local focused Backend pytest passed: `93 passed, 1 warning, 20 subtests passed`. The scoped Ruff command initially reported one remaining I001 import-order finding in `_register_local_computer_use_request`; the import block has been corrected in source commit `d27252e6`. Post-fix Ruff and pytest reruns are pending. `git diff --check` was clean. Existing local modifications under `backend/data/requests/` and untracked `data/` were reported and must remain untouched. No Wan Runtime installation or inference support is claimed.

---

## 2026-11-29 — Root-level managed GGUF architecture inspection (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The repeated Wan-to-llama.cpp misroute was caused upstream of Desktop's resolver. Root-level `.gguf` files in `GET /models` were listed by extension only and never passed through the bounded GGUF metadata parser; only nested package GGUF artifacts received `metadata.architecture`. Root-level inventory now parses GGUF metadata and exposes the exact `general.architecture` value in both `architecture` and `metadata.architecture`. Invalid/uninspectable files remain visible without inferred architecture or runnable status. A Backend API regression fixture uses `WanTransformer3DModel` and asserts the inventory returns that architecture.

Source commit: `97e9dc49`; Backend regression test: `6bee5133`. Developer-local focused pytest/Ruff/compileall and root diff-check are pending. No local PASS, Wan engine installation, or Wan inference support is claimed.

---

## 2026-11-29 — Prevent Wan GGUF misrouting when task metadata conflicts (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

A developer-reported runtime regression showed Wan 2.2 being presented with the legacy `llama.cpp-cli` engine despite the prior architecture-aware resolver. Source tracing identified the precedence defect: a generic/stale `text_generation` task returned before the resolver examined a recognized video architecture. The resolver now checks recognized GGUF video architectures first; Wan-family architecture can resolve only to the catalogued `video_generation` Runtime mapping, while other recognized video families remain unresolved. This video-architecture veto applies even when task metadata says `text_generation`. Ordinary GGUF text models retain the legacy llama.cpp route, and format-only GGUF remains ambiguous.

Source commit: `377d9661`; conflicting-task regression tests: `7e03dc9e`. Developer-local Flutter tests, formatter, analyzer and root diff-check are pending. No local PASS or executable Wan Runtime support is claimed.

---

## 2026-11-29 — Restore Downloaded Models GGUF engine routing and focus handoff (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

The Downloaded Models resolver preserves the legacy `GGUF` → `llama.cpp-cli` handoff when task metadata is absent, while explicit task metadata continues to take precedence except where a recognized GGUF video architecture vetoes the generic text route. Recognized Wan-family GGUF architecture metadata resolves to the catalogued `stable-diffusion.cpp` video mapping; other recognized video architectures remain unresolved until an exact engine mapping is admitted. The base format-only resolver remains ambiguous for GGUF. Desktop reads architecture from both GGUF parser metadata and Hugging Face model metadata. The previous focus/scroll/orange-card path is restored whenever a unique Runtime ID is resolved; unresolved models continue through the existing Runtime Discovery path.

Source commits: `d4a681d4`, `57c7dd4c`; resolver regression tests: `c89bf652`; focus/scroll regression test and catalog-count correction: `1ac05eb0`. The original local focused Flutter tests (21/21) and scoped analyzer passed before this follow-up. The new conflict regression still requires local validation. No new local PASS is claimed.

---

## 2026-11-29 — VG-01 model-agnostic video Runtime and Chat contract registered

Registered ADR-124 and the normative Video Generation Runtime and Chat Contract. The batch covers official installability/host audit for Diffusers, ComfyUI and stable-diffusion.cpp; source-specific typed video adapters; existing managed Runtime provisioning/consent/activation boundaries; complete model component packages; exact model-to-Runtime resolution; typed Backend video dispatch and cancellation; a video-specific Chat asset lifecycle; and Desktop Add Model/Composer/transcript integration. This is model-agnostic, not Wan 2.2-only. Current implementation gaps remain: CogVideoX T2V is limited to pre-provisioned Linux x86_64 CUDA and is not Chat-asset integrated; ComfyUI currently has a T2I adapter only; stable-diffusion.cpp has a GGUF/video catalog mapping but no accepted managed video Runtime path. Implementation has not started and no tests were run for this documentation registration. See `docs/architecture/ADR-124-video-generation-runtime-chat.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---
## 2026-11-29 — Installed Runtime inventory restart recovery (BACKEND TESTS PASS; RUFF FOLLOW-UP PENDING)

Developer-reported Backend pytest: 42 passed and 15 subtests passed; compileall completed without diagnostics. Ruff identified two I001 import-order findings, now corrected in commits `3d86f0d0` and `349df369`; post-fix Ruff rerun is pending. Desktop Flutter tests, formatter/analyzer, diff-check and live restart verification remain pending.

## 2026-11-29 — Installed Runtime inventory restart recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

A restart-state defect was traced to Desktop using the optional fail-closed Runtime Activation status endpoint as the source of Installed labels. The durable ManagedRuntimeRegistry is independent of activation trust/probe composition. A read-only authenticated inventory endpoint now exposes runtime IDs/versions directly from that registry, and Desktop reloads it on screen startup. Activation remains separate and fail-closed. Backend/Flutter regression tests are committed. Inventory failures now render as unavailable rather than not-installed and suppress Install until a successful read. Local validation and a live restart check are pending. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — llama.cpp official archive symlink compatibility (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The developer verified the exact `b12846` macOS arm64 archive against the GitHub-published SHA-256. Its 18 symlink entries are relative dylib version aliases, not hard links or special files. The TAR extractor now permits only safe in-root relative symlink chains that resolve to an archive-contained regular file and materializes each alias as an independent regular file in private staging. Escaping/missing/cyclic targets, hard links, special files and ZIP symlinks remain rejected; expanded-size accounting includes materialized copies. Regression tests were added. Source commit: `a048dae5`; test commits: `f13fe2d2`, `8f24ff84`, `0ce7db4a`; contract update: `57ee1c91`. Local focused pytest/Ruff/compileall/diff-check and a fresh managed installation remain pending; no Runtime installation, activation or inference success is claimed.

## 2026-11-29 — llama.cpp upstream download failure diagnostics (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

A fresh `b12846` install operation failed with `RUNTIME_UPSTREAM_DOWNLOAD_FAILED`. The previous downloader collapsed HTTP transport and local filesystem exceptions into one public reason, preventing diagnosis from the durable operation record. The downloader now maps those failures to bounded safe categories without exposing exception text, URLs, paths or response bodies; partial-file cleanup remains in place. A connection-failure regression test checks category propagation and cleanup. Source commit: `d69f9bba`; test commit: `6d38c0f2`. Developer-local pytest/Ruff validation is pending. No live download or installation success is established.

## 2026-11-29 — llama.cpp archive rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The fresh b12845 operation returned `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`. Repository inspection found that the native installer wrapped all `LlamaCppArchiveError` reasons in this generic code, preventing the provider's existing safe reason-code propagation from exposing the actual validator failure. The installer now preserves only bounded ASCII `llama_cpp_archive_*` codes and continues suppressing arbitrary exception details. A regression test covers the propagation boundary and confirms no Runtime is registered/published on rejection. Local focused tests/Ruff and a fresh live install remain pending. No extraction security check was relaxed; the exact b12845 rejection remains to be identified from the next operation.

## 2026-11-29 — llama.cpp diagnostic test isolation correction

The first local validation of safe install-error propagation found one failing regression test because it reused a single approval fixture for a success invocation and then a second failure invocation. The second invocation correctly stopped at candidate revalidation (`RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL`) before reaching the mocked installer failure. The test was split into independent success and failure fixtures, and the reported Ruff import-order/nested-context findings were addressed. Test commits: `747fea93`, `1e6b1a8a`. Rerun focused pytest and Ruff locally; validation is still pending.

## 2026-11-29 — llama.cpp installation diagnostic propagation

A new failed operation returned `0/1` with generic `RUNTIME_INSTALL_FAILED`. Source inspection shows `total=1` is emitted at the beginning of either archive extraction or publication, but the terminal operation record overwrites the stage, so the exact checkpoint cannot be determined from that old record. The provider previously hid nested installer reason codes after consent; it now preserves allowlisted safe codes and the operation manager validates/persists them without exposing exception text or paths. Regression tests were added. Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local validation and a new live install are pending. A fresh review/approval is required because the prior approval was consumed.

## 2026-11-29 — Stale llama.cpp failure no longer restored as current card activity

Desktop startup recovery now restores only non-terminal runtime install operations. A durable `failed`/`cancelled` result from a previous session is no longer displayed as current installation activity before a new Install action; completed results refresh installed-runtime state without stale progress UI. Current-session failures remain visible, and backend operation history is retained. Source commit: `b7896055`. Focused Flutter tests/format/analyzer are pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp post-download install failure

The reported operation completed the full 16,960,956-byte download but failed before extraction. Root cause in source: the archive installer emits `extracting` and `publishing` progress stages that were missing from the durable operation manager allowlist. The first `extracting` checkpoint raised `invalid_runtime_progress_event`, which was normalized to `RUNTIME_INSTALL_FAILED`. Both stages are now allowed and a regression test covers extraction/publication progress. Commits: `a772ba26`, `54ba7874`. Await local test results and a new install attempt; installation is not yet confirmed.

## 2026-11-29 — llama.cpp release metadata size limit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GitHub release-list JSON response ceiling was raised from 2,000,000 bytes to 16 MiB after the 30-release lookup exceeded the former limit. The response remains streamed and strictly bounded; archive download and extraction protections are unchanged. Regression tests cover a 3 MiB valid response and rejection above 16 MiB. Local validation and live release review remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp upstream review diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The generic `LLAMA_CPP_DIRECT_UPSTREAM_REVIEW_UNAVAILABLE` response was traced to an exception wrapper inside the llama.cpp provider that hid the upstream resolver's safe reason code. The provider now preserves safe upstream error categories, and the GitHub release resolver distinguishes rate limiting, access denial, missing endpoints, HTTP status failures, timeouts, network errors and invalid release payloads. Regression tests were added. Local validation of this batch and a live release review remain pending; no installation success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp card review failure visibility

The runtime-scoped review now preserves safe prerequisite failure codes instead of silently returning no direct candidate when managed storage or the measured macOS arm64 CPU target is unavailable. The consent API carries those sanitized codes to Desktop, and the standalone card displays errors even when no model runtime is focused. The developer's 57 focused pytest passes were recorded before this diagnostic patch; post-patch validation and a live release review remain pending. No download/install success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp Direct Upstream native installation source committed (LOCAL VALIDATION PENDING)

A native archive installation path is now implemented on `main` for the official `ggml-org/llama.cpp` macOS arm64 Metal release. It follows the MLX-LM provisioning architecture at the lifecycle level—server-owned candidate review, exact one-time consent, revalidation, bounded upstream acquisition, source-specific installation, inactive Registry publication—while using llama.cpp's own GitHub release archive rather than Python wheels. TAR.GZ/ZIP extraction rejects traversal, duplicate paths, links/special files and resource-limit violations and requires exactly one executable `llama-cli`. Its Mach-O header must include arm64 and the Registry stores the exact upstream asset URL/size.

Provenance is `direct_upstream_release`; Manifest v2 fields are not synthesized. GitHub publisher SHA-256 is checked when supplied; without it, the local digest is not publisher authentication. Desktop trust messaging is updated. The standalone llama.cpp engine-card review now prefers the direct official release candidate and falls back to the signed candidate when no direct release candidate is available. Source commits: `df0d8550`, `27b1602d`, `f3deb3a1`, `824fe5d2`, `ab0d14f2`, `1f42067a`, `1aec15fe`. Regression tests are committed; local pytest/Ruff/compileall/diff-check are pending. The Runtime remains inactive; activation/readiness/inference are separate gates. See `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — compileall and diff-check PASS

From the repository root, the developer ran `test -d backend/scripts && test -d backend/tests && python -m compileall -q backend/scripts backend/tests && git diff --check && echo "VALIDATION_OK"`. The command reached `VALIDATION_OK` without diagnostics. Record compileall and diff-check as PASS. Native macOS build, Mach-O audit, CLI smoke, signed release trust, managed installation, activation/readiness, and inference remain separately unverified.

## 2026-11-29 — compileall/diff-check working-directory correction (PENDING)

The latest attempt ran from repository root with incorrect `scripts`/`tests` paths and used `git -C .. diff --check`, which executed outside the repository. Neither validation passed. Correct command from repository root: `test -d backend/scripts && test -d backend/tests && python -m compileall -q backend/scripts backend/tests && git diff --check && echo "VALIDATION_OK"`. Focused tests (21/21) and Ruff remain PASS.

## 2026-11-29 — compileall command path follow-up (PENDING)

The developer's second compileall invocation ran from `backend/` but used `backend/scripts` and `backend/tests`, which do not exist relative to that working directory. The printed `VALIDATION_OK` is not accepted as compilation evidence. Correct rerun from the current `backend/` directory: `python -m compileall -q scripts tests && git -C .. diff --check && echo "VALIDATION_OK"`. Focused tests (21/21) and Ruff remain PASS; compileall remains pending.

## 2026-11-29 — llama.cpp audit test local validation update (TESTS + RUFF PASS; COMPILEALL PENDING)

After pulling `a360e9d714335a08a3b6e4086892759aa18e7376`, the developer reported 21/21 focused pytest tests passing and targeted Ruff passing. The run emitted one third-party AnyIO deprecation warning. The compileall invocation from repository root referenced `scripts` instead of `backend/scripts` and reported `Can't list 'scripts'`; rerun with repository-relative paths is pending. `git diff --check` emitted no diagnostics, but its exit status was not captured separately. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp audit test Ruff correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The recursive-submodule rejection test now uses a single parenthesized `with` statement, resolving the reported Ruff SIM117 pattern. Source commit: `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`. The developer's 21 focused tests passed before this lint-only change; post-fix tests, Ruff, compileall and root diff-check remain pending. No validation PASS is claimed for this correction. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp independent release audit evidence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The independent archive audit now records the exact recursive Git submodule status in schema v2 and rejects uninitialized/mismatched/conflicted submodule states. Tests cover both evidence capture and fail-closed rejection. The native macOS release runbook's malformed escaped code fences and line continuations were repaired and its target instructions consolidated.

Implementation commits: `860631d5`, `611fd69c`, `9b5f0563`; runbook correction: `c1edf3a9`. Local focused tests, Ruff, compileall and diff-check remain pending. The audit does not prove source-to-binary linkage, provenance, signature or Runtime trust. The native build, signed Manifest/trust/replay configuration, managed installation, activation/readiness and GGUF inference remain unverified. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp builder local validation PASS

Developer-local validation after pulling `68505255` passed: 19 focused Backend tests, Ruff (`All checks passed!`), `compileall -q`, and root `git diff --check`. The corrected builder and tests are covered. Next engineering gate is the actual native macOS build, standalone report review, archive/Mach-O audit and CLI smoke test. This does not establish signed release trust, managed in-app installation, activation/readiness or inference.

## 2026-11-29 — llama.cpp builder Ruff correction (LOCAL REVALIDATION PENDING)

Developer-local focused Backend tests passed 19/19 on `3257ebf0`. Ruff then reported 9 findings in the builder and its tests. Fixes were committed to `main` in `d6677b58`, `03abcd43` and `c9d0d75c`. The suite and Ruff have not yet been rerun after these changes. compileall and `git diff --check` produced no reported diagnostics in the earlier command sequence, but no post-fix result is available. Native macOS build, portability audit, signed release trust and managed installation remain unverified.

## 2026-11-29 — llama.cpp structured native build evidence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The release Builder now verifies the effective CMakeCache against the requested Release/Ninja/backend/build-feature configuration before continuing. Its versioned report captures the SHA-256 of the complete cache, CMake version, selected effective configuration/compiler identity and exact recursive submodule status. The optional `--report-output` writes a separate JSON file atomically with restrictive POSIX permissions and refuses to overwrite an existing path. The native macOS runbook now saves this report and requires `--macos-portability-audit` for the archive audit.

Implementation and regression tests are committed directly on `main`. Local Backend tests, Ruff, compileall and diff-check are pending; no PASS is claimed. This is unsigned local evidence only: it does not prove source-to-binary linkage, reproducibility, upstream provenance or Runtime trust. No signed release candidate, trust/replay input, managed installation, activation/readiness or GGUF inference is established. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`, `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — Downloaded Models engine handoff and llama.cpp review (MERGED TO MAIN; FOCUSED TESTS PASS; ANALYZER RERUN PENDING)

Desktop now resolves a unique model-format-to-engine mapping, shows the exact installed engine name, and routes **Install engine** to the matching Bundled inference engine card with scroll and orange border/shadow focus. The llama.cpp card enters the existing runtime-scoped signed Manifest v2 review path without requiring model task metadata. This does not bypass signed artifact verification, trust roots or replay protection. The release acquisition configuration and signed llama.cpp release candidate are not provisioned; managed download/install remains blocked until those release-owned inputs and the independent archive audit are complete. Merged through PR #348 at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`. Developer-reported focused Flutter widget/catalog tests passed 17/17. The one reported analyzer info diagnostic was corrected directly on `main` in `848fd006e7ec349592b6bc47660fe46b4d73734e`; analyzer rerun, formatter and diff-check remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — Engine-card candidate action layout correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS widget validation reached 137 passing tests and 1 failure: the OpenVINO candidate-action Column overflowed vertically by 4 px inside its bounded engine card. The existing non-MLX Decline/Defer/Install verified candidate controls were compacted without changing their callbacks or approval flow. MLX-LM's first Install click remains its single explicit consent; its second approval button remains absent. Fix commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`. Targeted analyzer reported 86 info-level diagnostics and no warning/error diagnostics; it is not clean. Local rerun of focused tests, formatter and diff-check is pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — MLX-LM card workflow test-fixture compile correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS validation on the preceding UI batch found a Dart compile-time error in the MLX-LM compact-candidate widget-test fixture: a const list contained the non-constant expression 'a' * 64. The fixture list is now runtime-evaluated; production code and installation/consent behavior are unchanged. Fix commit: 577ad75abe5231d44f758a78a515dc4fd216687d. The rerun of both focused Flutter test files and analyzer is pending; the prior run is recorded as FAIL, not PASS. See docs/history/VALIDATION_LOG.md.

---

## 2026-11-28 — MLX-LM wheelhouse timeout diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE ACQUISITION PENDING)

Developer-reported macOS validation on source HEAD `de73d91c16e9bac45cd28e89d82eb7c0b79a591b5` passed all 10 focused acquisition/API tests, including timeout progress reporting and staging cleanup; targeted Ruff; targeted compileall; and repository-root `git diff --check`. The duplicate regression-test definition was removed in commit `cbc2531ee37916365cf983016e19071da5b27f83`. The 300-second global deadline remains unchanged. This establishes mocked/source-level timeout diagnostics only; live PyPI acquisition and its actual progress payload, managed installation, activation/readiness and inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-28 — MLX-LM Simple Index response bound validated (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

The dedicated 16 MiB PEP 691 Simple Index response ceiling is now locally validated on synchronized `main` at `064bad418`: 30 focused Backend resolver/API tests passed, targeted Ruff passed, targeted compileall completed without diagnostics, and repository-root `git diff --check` plus `git show --check --oneline HEAD` completed without diagnostics. Root-release and dependency version-release metadata remain capped at 8 MiB. This closes focused source validation only; live PyPI review/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM Simple Index response bound correction (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

The reported `pydantic-core` PEP 691 Simple Index response (8,447,184 bytes) exceeded the former 8 MiB shared metadata cap by 58,576 bytes. The MLX-LM resolver now has a separately bounded 16 MiB Simple Index response limit; pinned root-release and dependency version-release metadata retain the 8 MiB limit. Existing 16,384-file, 2,048-version, 32-candidate, request, package, wheel and 120-second resolution bounds remain in force. A regression fixture exercises a valid Simple Index response above 8 MiB. Local unittest, Ruff, compileall and diff validation are pending; no PASS is claimed. Live PyPI review, wheelhouse acquisition, managed installation, Runtime activation/readiness and inference remain unverified.

---

## 2026-11-28 — MLX-LM Simple Index oversize context diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

The latest Desktop rerun surfaced `MLX_LM_PYPI_SIMPLE_INDEX_METADATA_SIZE_LIMIT`. Simple Index oversize failures now carry the canonical dependency project name, observed/declared response bytes and configured limit through the API and Desktop error message. No response body or URL is exposed. The shared root/version metadata ceiling remains 8 MiB; the Simple Index now has its own 16 MiB ceiling. Developer-reported macOS validation at `1423e12d0cf236f78ac31a663be6c7075737439c`: 28 Backend resolver/API tests passed, targeted Ruff and compileall passed, 124 focused Flutter service tests passed, and repository-root `git diff --check` completed without diagnostics. Another live PyPI review is required to identify the exact oversized dependency. Successful acquisition, managed installation, Runtime activation/readiness and inference remain unverified. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI metadata size diagnostics validated (FOCUSED SOURCE VALIDATION PASS)

The stage-specific metadata-size diagnostics are implemented on `main` for pinned root-release metadata, dependency PEP 691 Simple Index metadata and dependency version-release metadata. Root/version metadata remains capped at 8 MiB; the PEP 691 Simple Index has a separately bounded 16 MiB cap. Existing streaming and resource bounds remain enforced.

Developer-reported macOS validation after fast-forward pull to source HEAD `650d9b973fe1aefe0b3e122eceb08cb078c66ea`: 8/8 focused Backend contract tests passed; targeted Ruff passed; targeted compileall and `git diff --check` (run from `backend/`) completed without diagnostics. This closes the focused source-validation gate only. The next live PyPI review must identify the exact oversized response stage. Successful resolution/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI invalid release-key handling (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

The MLX-LM recursive PyPI resolver now parses dependency constraints separately from release candidates. A release mapping key that is not a valid PEP 440 version is skipped as an unusable candidate; malformed dependency constraints still fail closed with `mlx_lm_pypi_dependency_constraint_invalid`. The resolver regression fixture now includes a legacy invalid release key alongside a valid compatible release. Candidate ordering, prerelease exclusion, dependency constraints, metadata/request/package bounds, wheel selection and the existing installer/trust boundaries are unchanged.

Implementation commit: `bcfc0189e83990677452e11585c483e5b3ab7a54`.
Regression test commit: `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.

Local macOS validation has not been run in this environment. The focused unittest, Ruff, compileall and diff-check commands remain pending; this correction is not marked validation-PASS. Live PyPI resolution/acquisition, managed installation, Runtime activation/readiness and model-backed inference remain separate acceptance gates.

---

## 2026-11-28 — MLX-LM Runtime-1 provisioning source validation PASS (operational smoke pending)

The MLX-LM provisioning slice is implemented on `main` for the exact `darwin/arm64/metal` target with CPython 3.14 support. It adds bounded recursive PyPI dependency resolution, an immutable wheelhouse contract, streamed wheel acquisition with per-wheel size/SHA-256 verification against PyPI release metadata, a candidate bound to the exact wheelhouse, the existing one-time consent/review workflow, and a source-specific strategy inside the existing `RuntimeManifestV2Installer`. Installation uses a managed virtual environment and exact wheel paths offline (`--no-index --no-deps --only-binary=:all:`), then publishes the MLX-LM package inventory as an inactive Runtime record through the existing registry transaction/recovery path. No parallel installer or fabricated Manifest v2 identity is introduced.

Trust remains accurately scoped: `source_kind=direct_upstream_pypi`, PyPI release metadata is the digest reference, `publisher_identity_verified=false`, and `signed_candidate_bound=false`. The implementation does not claim publisher authentication or a MYAGENT signature. It does not activate the Runtime, run Adapter readiness, load a model or perform inference.

Developer-reported local Backend validation on synchronized `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0`:
- Focused Runtime/consent/installer suite: **116 tests passed, 0 failures, 0 errors**.
- Targeted Ruff over the 15 MLX-LM, consent, installer, API and test files: **All checks passed!**.
- `python -m compileall -q agent api tests`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

The earlier Desktop-focused run on the implementation revision passed **134 Flutter tests**; targeted `flutter analyze` reported 86 info-level diagnostics and no warning/error diagnostics. The final backend-only fixture corrections did not change Desktop files. This is focused source validation, not live provisioning acceptance. Actual PyPI wheelhouse acquisition, managed installation on the target Mac, Registry inspection, activation/readiness and model-backed inference remain separate gates. See [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime Package Installation Contract](protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md), [Runtime Install Consent Contract](protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), [Runtime Roadmap](roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow validated

Batch UI-1 is implemented on `main`: the standalone OpenVINO review action is removed and Candidate review plus the existing durable installation operation presentation are scoped to the corresponding Bundled inference engine card. Progress, package progress, errors and cancellation are shown with that Runtime card. The Backend single-active-install-operation constraint remains unchanged. Developer-reported local macOS validation passed: 9 focused Flutter tests, targeted Flutter analyze with no issues, and root `git diff --check`. This does not make the other planned Runtime engines installable and does not include activation, readiness or inference. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline validation

The complete wheelhouse acquisition deadline is now 300 seconds; the existing 30-second per-request HTTP timeout and all origin, redirect, byte-integrity, resource-bound and atomic-publication checks remain unchanged. Developer-reported local validation passed: 36 focused tests, targeted Ruff, compileall and `git diff --check`. The live retry is still pending after the previous attempt timed out under the former 120-second global deadline. Batch 4B remains open for operational acceptance; no successful new acquisition, installation, activation, readiness or inference is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-28 — OpenVINO recursive PyPI metadata bound validated

The OpenVINO recursive PyPI resolver's per-response metadata ceiling is 8 MiB (previously 2 MiB). This accommodates the observed NumPy project index response of 3,785,289 bytes while retaining declared-length and cumulative streamed-byte enforcement. The change is limited to `OpenVinoPyPiReleaseResolver`; other PyPI consumers and wheel/acquisition bounds are unchanged.

Developer-reported macOS validation after pulling `main` at source HEAD `849947e58d6bb4f54eae0f1e32237f074be88209`: 42/42 focused Backend tests passed across the OpenVINO resolver, wheelhouse contract and Runtime Discovery API; targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics. Regression coverage accepts metadata above 2 MiB and rejects metadata above 8 MiB. See `docs/history/VALIDATION_LOG.md`.

This closes only the focused source-validation gate for the metadata bound. A live PyPI review/acquisition and real installation smoke remain unverified. Batch 4B remains OPEN; installation, Adapter health/readiness, activation and model-backed inference acceptance are not implied.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B5: OpenVINO Direct Upstream installer integration (FOCUSED LOCAL VALIDATION PASS; BATCH 4B REMAINS OPEN)

The existing `RuntimeManifestV2Installer` now contains a source-specific OpenVINO wheelhouse strategy; no parallel installer or synthetic signed-manifest identity was added. After a fresh PyPI resolution and exact approval revalidation, the installer revalidates the wheelhouse fingerprint and every wheel's size/SHA-256, creates a managed CPython virtual environment in private staging, installs only the explicit wheel paths offline (`--no-index --no-deps --only-binary=:all:`), runs `pip check` and a package import/version probe, then atomically publishes one inactive OpenVINO Runtime Record through the existing Registry transaction/recovery path.

The record carries all three root/transitive distribution versions and Direct Upstream provenance (`source_kind=direct_upstream_pypi`, `upstream_source=https://pypi.org`, wheelhouse fingerprint and Python version). Manifest sequence/digest and package archive digest remain absent; publisher identity and signed-candidate binding remain false. The existing durable install operation owns progress and cancellation. The installer does not activate the Runtime, run the Adapter health/readiness probe, or execute model inference. The import/version probe is installation verification, not Runtime readiness.

Developer-reported local validation on synchronized `main` at source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`:
- Backend focused suite: **153 tests passed, 0 failures, 0 errors**.
- Focused Ruff over the 9 changed Python files: **All checks passed**.
- `python -m compileall -q agent api tests`: completed without diagnostics.
- Root `git diff --check` and `git show --check --oneline HEAD`: completed without diagnostics.
- Desktop `flutter test test/native_inference_service_test.dart`: **121 tests passed**.
- Targeted `flutter analyze` for the Native Inference service, screen and test: **86 info-level diagnostics; no warning/error diagnostics**. Dart formatting was explicitly waived.
- Test-generated files under `backend/data` were restored/removed; developer then confirmed `git status --short` was empty.

This closes focused source-level validation for Batch 4B5. It does **not** claim a real PyPI-to-managed-venv installation smoke, Adapter health/readiness, activation, or model inference. The broader Batch 4B remains open. See `docs/history/VALIDATION_LOG.md`.

Relevant source HEAD: `4ae295713ed7db2616f207d05777fa68a8cf7ece`.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4: Direct Upstream consent identity and review (FOCUSED LOCAL VALIDATION PASS; BATCH 4B4 CLOSED)

Added a distinct `direct_upstream_pypi` consent identity bound to the official PyPI source, Python version and exact wheelhouse fingerprint. It does not fabricate a signed-manifest sequence or digest. The existing consent provider/API now performs fresh Direct Upstream resolution and wheelhouse validation and returns exact per-wheel project/version/URL/size/SHA-256 metadata. Desktop parses this multi-wheel review response.

Developer-reported local validation on synchronized `main` at `a0e4c25a8aca10903887d8b813e62626049d8bd2`: targeted Backend Ruff passed, 108 Backend tests passed, targeted compileall completed without diagnostics, 121 focused Flutter tests passed, and root diff/show checks completed without diagnostics. Targeted Flutter analyze reported 85 info-level lint diagnostics and no warning/error diagnostics; Dart formatting was explicitly waived. See `docs/history/VALIDATION_LOG.md`.

The existing manifest-only installer still rejects Direct Upstream; approval remains fail-closed and `installable=false`. No managed venv, wheel installation, Runtime registration, activation or inference is claimed. Batch 4B4 focused source validation is closed; Batch 4B remains open. Next: integrate with the existing bounded operation/installer lifecycle without creating a parallel installer.

Relevant commits: `e742a122ffb423ef34d2e71e35184d1c8b99f53d`, `59f8f029`, `331864588e54e224ec2d794d36b834e663b6df67`, `1784f8f7087adffb239ce4c71e15f0371e717eb0`, `a0e4c25a8aca10903887d8b813e62626049d8bd2`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B2: OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

Implemented the authenticated, read-only macOS arm64 CPU endpoint `GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates`. It checks stable PyPI releases for `openvino`, `openvino-genai` and `openvino-tokenizers`, compares managed Runtime Registry versions using PEP 440, and treats missing/ambiguous installed versions as unknown. Release dates are informational. No download, installation, activation, Runtime mutation, signing, manifest or replay mechanism is introduced.

Developer-reported local validation on synchronized `main` at `bac33b13676172af68aaea579adefa2e1b821f46` passed: 42/42 focused Backend tests, targeted Ruff, targeted compileall, root `git diff --check` and `git show --check`. Batch 4B2 focused source validation is closed. This does not establish publisher authentication, signed-candidate binding, managed venv creation, package installation, Runtime registration/activation or model inference. Batch 4B remains open; production installation remains blocked on genuine release-owned signed-candidate and trust/replay inputs. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 CLOSED (focused local validation PASS)

Developer-reported local validation passed at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`: 46/46 focused Backend tests, targeted Ruff, compileall, `git diff --check` and `git show --check`. OpenVINO wheelhouse acquisition now verifies actual downloaded bytes against PyPI release metadata after explicit consent and fresh fingerprint review. This remains metadata-only integrity, not publisher authentication or MYAGENT signed-candidate authorization. No managed venv, installation, Runtime registration, activation or inference is claimed. Batch 4B1 is closed; broader Batch 4B and production installability remain blocked on genuine release-owned signed candidate and trust/replay inputs. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B1: OpenVINO wheelhouse byte acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING; INSTALL BLOCKED)

Added a consent-gated OpenVINO wheelhouse acquisition path for the exact metadata wheelhouse reviewed by the authenticated PyPI review endpoint. `POST /api/v1/native-inference/runtime-discovery/openvino/pypi/acquire` requires explicit consent and the reviewed `wheelhouse_fingerprint`. Backend resolves the release set again against the measured macOS arm64 / CPython target and rejects a stale fingerprint before any download.

The acquirer revalidates the immutable wheelhouse contract, restricts every artifact to HTTPS `files.pythonhosted.org`, disables redirects and environment proxy inheritance, requires exact declared size, enforces per-wheel (256 MiB), aggregate (1 GiB) and total-time (120 s) bounds, streams raw bytes into a private staging directory, computes SHA-256 over the received bytes, and compares each result to the PyPI release metadata digest. Only a completely verified set is atomically published under the metadata fingerprint. Partial staging is removed on failure. File writes are moved off the async event loop.

**Trust and lifecycle boundary:** matching downloaded bytes to a PyPI JSON digest establishes consistency with that metadata response only. It does not verify publisher identity, a release signature, or a MYAGENT trust root. The persisted verification record explicitly says `publisher_identity_verified=false`, `signed_candidate_bound=false`, `installable=false` and `installation_status=not_installed`. No virtual environment is created and no wheel is installed or imported. Batch 4B1 is source-implemented; local validation is pending. Batch 4B remains open.

The next steps—binding this exact wheelhouse to a genuine signed Runtime candidate, authorization through the existing trust/replay/consent path, creating an isolated managed CPython environment, and offline installation—must not proceed until release-owned signed candidate data, trust configuration and replay protection are available. The current generic Manifest v2 installer remains ZIP/TAR.GZ-only; no parallel or unsigned wheel installer is introduced.

Implementation commits: `bf064c9ac6b5313d437ac27f3c7a05b0a495a9da`, `47da5dea74145d46cd7c1114c29be5d8c8a5e2ed`, `58d3eea39594e006d7a2e90dec0a80ac9c944852`, `129166320072c3be69612c83d663eb97bd4229bf`, `b6b39089f0c62517ba508e324055a6e93732dccc`, `4d801e5a18ac2da43adc23bf73c7e88147f195bd`, `d19fde69b7ef71f6e00a62a6513f0dbe63575c66` and `e73c87bf540dd5479fb9acd71488346e4b357a52`, `940dde1a9666136c34a30520d04b06013d827674`, `a073d236f26d3710cd54d1e7ef60827cf394e2fa`, `e6666b1191c57db1f6c1adebcbd1d8d672911597` and `a3f688cc9077303f9420ab67d00111eec4a28c5a`. Focused unit/API tests were added; developer-local unittest, Ruff, compileall and diff validation are pending. Do not update the Validation Log until the developer supplies successful local output.

---## 2026-11-27 — ADR-123 Phase II Batch 4A: bounded recursive OpenVINO wheelhouse resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

The PyPI resolver expands the pinned OpenVINO 2026.4.1 / GenAI 2026.4.1.0 / Tokenizers 2026.4.1.0 roots into the active transitive PEP 508 dependency closure for CPython 3.11–3.14 on macOS arm64. It evaluates target markers and combined version constraints, selects compatible non-yanked binary wheels for the measured CPython implementation, enforces release-level and per-wheel Python constraints, and validates the completed graph through the immutable wheelhouse contract. Bounds include 128 packages, 512 metadata requests, 32 candidate releases per dependency, 2 MiB metadata responses, 256 MiB per wheel, a 1 GiB aggregate wheelhouse cap and a 120-second dependency-resolution deadline. The resolver does not backtrack; later constraint conflicts fail closed.

Developer-reported local validation on source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847` passed: 38/38 focused Backend tests, targeted Ruff (`All checks passed!`), targeted compileall, `git diff --check` and `git show --check`. Batch 4A focused source validation is closed. The result remains metadata-only and `installable=false`: no wheel bytes are downloaded or verified, no publisher trust or signed-candidate binding is established, and no managed Python environment or Runtime installation is created. Batch 4B is separate. See [Runtime Discovery Contract](docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md) and [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).
---
## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

The fixed Bundled inference engine cards are connected to the existing model-scoped compatibility → signed candidate review → one-time consent → durable install operation workflow. A card's Install action is enabled only for its exact mapped Runtime ID when the current model/host compatibility response reports both `installable=true` and `inference_adapter_available=true`. The selected model/source/revision/artifact/task identity is retained, and the review list is restricted to the selected Runtime ID.

Approve reuses the existing fresh Backend trust/replay/candidate checks, durable operation manager, downloader, installer and inactive Registry publication. Desktop polls/restores operation state, displays stage/package progress, supports cancellation and refreshes installed inventory after completion. The 30-entry discovery catalog remains non-authoritative and unchanged (`install_supported=false`). No production trust, replay checkpoint, signed artifact or new installable Runtime is claimed. Developer-reported macOS validation passed: 126 focused Flutter tests, targeted Flutter analyze with no issues, and the focused Backend consent/operation suites (33 tests, reported earlier). Focused source validation is complete; production acquisition remains fail-closed.

See [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime install consent contract](docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), and [Desktop Local AI Setup](docs/desktop/LOCAL_AI_SETUP_SCREEN.md).

---

## 2026-11-27 — ADR-123 Phase II Batch 2: Signed Catalog & Manifest (SOURCE VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

Batch 2 extends the existing Runtime Manifest v2 signed-catalog contract to Linux and Linux CUDA targets. Linux CPU/CUDA and invalid backend/OS combinations have focused regression tests. The canonical signed catalog is a multi-package Manifest v2 payload; unsigned discovery catalogs remain non-authoritative. Existing Ed25519 signing/verifying, release trust store, durable replay checkpoint, exact artifact digest/size binding and dependency resolver are reused.

No production manifest was signed and no Runtime is declared installable: actual measured target archives, release-owned private signing key, approved artifact/manifest endpoint, bundled public trust configuration and production replay checkpoint remain external release blockers. Generic installation still accepts ZIP/TAR.GZ only. Developer-reported macOS validation passed: 95/95 focused tests, targeted Ruff, compileall, `git diff --check` and `git show --check` on source HEAD `0a962e63815754006030b5f3567fcfd36320fbf5`. This closes focused Batch 2 source validation, not production release or operational acceptance; production acquisition remains fail-closed.

Governing contracts: [Trusted Runtime Catalog](docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md), [Runtime Release Signing](docs/protocols/RUNTIME_RELEASE_SIGNING.md), and [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).

---
## 2026-11-27 — ADR-123 Phase II activated: Runtime Installability Audit (SOURCE DOCUMENTED; LOCAL VALIDATION PENDING)

Phase II now starts with Batch 1, the 30-runtime installability audit: [docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md](docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md). It records each official upstream source, the Adapter's currently declared host tuple, the upstream distribution family and known execution dependencies. It explicitly distinguishes Adapter target from verified install target and does not mark any Runtime installable, active or ready based on discovery metadata.

Repository evidence at main baseline `03fadb7f7a4ec1df1914d078cf5c9d95f752f803`: the signed Manifest v2 installer is install-only and publishes inactive records; ZIP/TAR.GZ are the currently supported archive formats; Ollama Windows x86_64 acquisition and OpenVINO wheel metadata review are partial discovery/review slices; production acquisition remains fail-closed until release-owned trust configuration and replay checkpoint are provisioned. The audit is a source/documentation milestone only. No local validation, real package installation, activation or model inference is claimed.

Governing decision: [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md). Next: resolve one exact Runtime/host package candidate and its complete dependency closure without introducing a parallel installer.

---

## 2026-11-27 — BentoML and Ray fixed local embeddings adapters (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered two source-specific inference drivers:
- `BentoMLManagedInferenceAdapter` in `backend/agent/inference/bentoml_runtime_adapter.py`
- `RayManagedInferenceAdapter` in `backend/agent/inference/ray_runtime_adapter.py`

Both support only `pytorch` + `embeddings` on `linux/x86_64/generic/cpu`, using an existing app-managed Python environment and a trusted local TorchScript encoder directory containing `model.pt`, `config.json` and `tokenizer.json`. TorchScript is executable content; artifact provenance is not verified by these adapters and must be established by the existing trusted-artifact approval path.

BentoML writes a fixed MYAGENT-owned Service module into a private temporary directory and starts it on `127.0.0.1`; no user Service module or remote model reference is admitted. Ray starts a fresh local cluster bound to loopback, with one CPU, a 100 MiB object store and no dashboard, and creates only the fixed MYAGENT-owned Actor with retries/restarts disabled. It does not attach to remote clusters or accept user Actor/Worker code. Both expose task-specific `embed_text()`, reject generic `generate()`, serialize requests, bound resources/deadlines/output and terminate owned processes on cancellation or failure. Neither adapter installs dependencies or downloads models.

The registry now contains 28 implemented drivers and two deferred declarations across 30 identities. SpeechBrain and ESPnet remain deferred because their current upstream model/configuration loading paths can execute dynamic imports or model-class construction; no safe fixed model contract has been established. The initial developer-local run reported 54 tests (52 passed, two model-preflight errors), two Ruff `TRY004` findings and one `I001`; compileall and root diff-check completed without diagnostics. The two adapters now permit only macOS's canonical `/var` → `/private/var` alias while rejecting arbitrary symlinked parents, JSON type validation uses `TypeError`, the registry import is normalized, and symlink-parent regressions are added. Post-fix local unittest/Ruff/compileall/diff-check rerun is pending; no post-fix validation PASS is claimed. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`. Real Linux model-backed smoke and API/Desktop dispatch are also pending.

Source commits: Ray adapter `b8f9ab6aae86d29b0bef108c03c19df046f2ea92`, Ray tests `e9ac342cd4fee3d3e97c4b492a1a082709d2e2e5`, registry Ray `bd5bd3ab664fd180ea34a18f851c90516a75983b`, Ray registry tests `20c1044c1bb479692517f8945da66f9541ccd9e5`; BentoML adapter `c761b9c18d4a4d3da8852c89ab2aa13747789a9f`, BentoML tests `d7e1d71c969e9da1062333f1cb2478e4a6d132bf`, registry BentoML `6029282761ca8db1ee8b95efb4a751b0412cc9d5`, BentoML registry tests `4ee00192deabe9a6af3f3885e4d2dc0232231d87`. Hardening follow-ups: Ray temp cleanup `f1ef9faa610affff405743fd3ab06170d7720f26`, Ray loopback binding `5eeb246b45fd6dca009e017fc7092af4262c8d05`, Ray loopback regression `5cf0197719dfa3083b3069893890c53c0dc856e0`, BentoML health-output bound `4df5e38a9097674700f837426743e2f9c0644d36`. Additional follow-ups: preserve Ray catalog format declarations `7698786ff4d81a9e6505ef4d80a378bf6aee5015`, assert declared-format regression `38f7c78b4148d11da51f823dd2ea731732e28961`, normalize JSON decode errors `5dc2afcfee0cd31c7faea5700f8a95f3e64116aa` / `77f172679ec6a93f54fb3116422b5f18491d348f`, remove redundant BentoML HTTP exception type `27be3c8bd762294bdbd6f5cdd339466acd8b54d9` and cancellation-safe BentoML health-probe cleanup `09d497e47d4eb1fe907527fd5675fa965cc67aed`, module-scope import cleanup `ef0b5e14afa1854cfa7fa1256c65f2407665f539`, and deadline-aware BentoML API request timeout `5ac7e612fb59bdc83b7cb3677e3affdfef457b02`, and correct the BentoML service test's TorchScript `.eval()` assertion `bfe23a73ef45d396c8631a58a5786b6570ebc7d2`.

Official API references: https://docs.bentoml.com/en/latest/build-with-bentoml/services.html, https://docs.ray.io/en/latest/ray-core/actors.html, https://docs.ray.io/en/latest/ray-core/api/doc/ray.init.html.

---

## 2026-11-27 — Triton ONNX embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `TritonManagedInferenceAdapter` for one local ONNX BERT-style encoder on `linux/x86_64/generic/cpu`. The adapter creates a temporary single-model repository containing only the selected `model.onnx`, starts the already-managed Triton server with `--model-control-mode=none`, HTTP bound to `127.0.0.1`, and relies only on Triton's built-in ONNX Runtime backend. It validates the generated model config for exactly `input_ids` + `attention_mask` (`INT64`) and `last_hidden_state` (`FP32`), accepts bounded token IDs, performs masked mean pooling, and terminates the owned server process on completion, timeout or cancellation. Caller-provided Triton repositories/configuration, Python/custom backends, extra ONNX files, remote endpoints, GPU and generic generation are unsupported; generic `generate()` fails closed and the task-specific entrypoint is `embed_tokens()`. The model must already have passed the app's trusted artifact approval path; this adapter does not verify provenance. Registry inventory: 28 implemented drivers and 2 fail-closed declarations across 30 identities. First developer validation on macOS ran 49 tests (47 passed, one failure and one error); both test failures traced to rejecting the canonical `/var` → `/private/var` alias. Ruff found registry import ordering (`I001`) and exception typing (`TRY004`). The path fix and lint fixes are committed in `a47a9cb94faf2671a977d3d5730a557a0094b151`, `0730485efd4c1fe20e55bf2b72631b8acb3da2ad` and `b21b8dfc54b69786fa2d10a011bea67c909929a9`; post-fix developer-local validation on pulled revision `616b790c6` passed: 49/49 focused adapter/registry tests, targeted Ruff (`All checks passed!`), targeted compileall and root `git diff --check` (both completed without diagnostics). This supersedes the initial failed run and closes source-level validation only. Real Linux Triton + ONNX model smoke, API/Desktop task dispatch and operational acceptance are unverified.

Official Triton references: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_repository.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_configuration.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/backend/docs/python_based_backends.html.

The two remaining declarations are SpeechBrain and ESPnet. Their configuration/model-loading paths remain fail-closed because they can load dynamic Python/configuration or model classes; no safe fixed model contract has yet been established for these integrations. BentoML and Ray now have narrow app-owned local embeddings drivers as documented above.

Source commits: adapter `e6c52f4ee9eb0b0093157df630f916c517ab4d48` and hardening follow-ups through `b21b8dfc54b69786fa2d10a011bea67c909929a9`; registry `1c8f8e70f43a79dd7b371a307b89b706b1eecf16`; focused tests `5e9d8b18abffb779c6381915340a572cbd852ffd` / `e5d7eacd4c087209e7c90b7c0b64068984db849a` / `097174bd4d492b2dc76dfab846e0245f43e354c1`; registry regressions `3e386a1f2ab136170f744a83616257b1c719ee80` / `79667c98dbecdb13663c82037e838a8cf428252f`. Focused local source validation is complete; Linux model-backed smoke, API/Desktop dispatch and operational acceptance remain pending.

---

## 2026-11-27 — TensorRT static-engine image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `TensorRTManagedInferenceAdapter` for a narrow local TensorRT image-classification contract on Linux x86_64 CUDA. It accepts one prebuilt `model.plan` plus a strict manifest, supports one static rank-4 image input and one static output, and uses TensorRT named I/O with bounded serialized child-process execution. Dynamic shapes, multiple I/O tensors, non-float tensor types, engine building, custom plugin loading, generic text generation and object detection are not supported. Generic `generate()` fails closed. TensorRT plans contain executable CUDA tactics; only app-approved artifacts may reach the adapter, and the adapter itself does not verify provenance/signatures. API/Desktop dispatch and real CUDA model smoke remain pending. Developer-reported macOS validation is complete: 48 focused adapter/registry tests passed, targeted Ruff passed, compileall completed without diagnostics, and root `git diff --check` passed. This closes source-level validation only.

The registry inventory is now 25 implemented drivers and 5 fail-closed declarations across the unchanged 30 identities. ComfyUI now has a restricted built-in-node text-to-image driver: one local `.safetensors` checkpoint, fixed core-node execution, no caller-supplied workflow, no external custom-node loading, Linux x86_64 CUDA only, bounded dimensions/steps/output/deadline and child-process cancellation. Its generic `generate()` remains unsupported; the task-specific entrypoint is `generate_image()`. SpeechBrain, ESPnet, Triton Inference Server, BentoML and Ray remain fail-closed with runtime-specific reasons and empty supported matrices. The ComfyUI source implementation and focused tests are committed; developer-local validation and Linux CUDA model-backed smoke are pending. ComfyUI source commits: adapter `cfa728dbd42e771e49f1a39c2d2e805c1e389159`, registry `42ad95e53c926a13a7ea1dc31423798486ced5e3`, focused tests `78625abce1638475d1a075c1e1f7a08be32d7908`, registry regression `82e12602331b645f2a557d0fdb5b71150ab2d075`, and hardening follow-ups `71cbe572a91a52ae760cd0beda12487aefb5dd21`, `76f4bab6b029bc3eb4cd35ec8d82f21fc022bbf6`, `ec8c6ca18184e4684cbe306dfde526e57e4fc193` and `c1c0b24f356374f39170631a82a52fc51807ee0f`.

Source commits: adapter `13381cdb5c4e508018cf154720948d1c1f2d80c2`, registry `eb05b9e4c8e5b514cf4d8b057c1e06fd2f8cb3a5`, tests `951edc7444bbbd29714270bbd19e998b65b1bbef`, registry regression `07f046b62a5786cea37cf78eb949a736e5be5373`, request-validation follow-up `90f4d22a2add93a83c9f774cc503370207cf5ce2`; artifact-layout/manifest/output hardening `734fb32d52980a0cac3e1e187ec4d06f1d3e75e1`, `650f9c253ec33eb7762ed87459882690e091a025`, `760c9619ec6a5318d53960f9f2b3b976f129eef7`, `4fac3cb787ba731bfa43a865160abe20d1dcd92d`; child-script corrections `a3e1c225582b3f74f1ca3a8ed8eec99e9376c6ac`, `c350f6470d6bb57727c35643fc7d7cd7891c9468`; linear device-tensor binding guard `67c8cc78420478986e8b3919625faf038df2b875`.

---

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered `NemoSpeechManagedInferenceAdapter` for local NeMo `.nemo` ASR checkpoints on `linux/x86_64/generic/cpu`. The narrow contract accepts one local 16 kHz mono PCM WAV file and one local NeMo archive containing `model_config.yaml` and `model_weights.ckpt`; it uses the documented `ASRModel.restore_from(..., map_location='cpu')` and `model.transcribe(audio=[...], batch_size=1)` path. CUDA is disabled in the isolated child environment, and execution is offline, serialized, deadline/output bounded and process-group cancellation-safe. Archive members are inspected without extraction and unsafe paths, links, special files, excessive file counts and expanded size are rejected. Generic text generation, TTS, speaker recognition, GPU, other hosts, model downloads and dependency installation are not supported. The registry inventory is 23 implemented drivers and 7 deferred declarations across the unchanged 30 catalog identities. Local unittest, Ruff, compileall and diff-check are pending; Linux model-backed ASR smoke, model-specific compatibility, dependency availability and operational acceptance remain unverified.

Official API basis: https://docs.nvidia.com/nemo/speech/nightly/asr/inference.html and https://docs.nvidia.com/nemo/speech/nightly/core/api.html.

Follow-up commits: NeMo catalog format `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`; registry metadata and import-order corrections `acbf920097901b927dcd8b68fec50d19f258b4a2`, `aa35330a4ea5e6ec7758fff5e09996e044177467`; regression assertions and dispatch coverage `00b9fc4b6acd24b5d639f5b3207ea8e997f625f3`, `d039764d187890a21b5b0ef6641574049b9cf1ad`, `8df4ad76e9441196664167a857ec247c04137a37`; source hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `c1cd2f3e6689ac202bcaccaec8795f3495e664ae`, `20648774b0077220029129a587eac7f92ec9ca88`.

Source commits: adapter `26c94e64c9e7865e9fc20e6d807a76c583bff61a`, registry `afce335f77f7db2e02d26a0309383bf43a21c30f`, tests `27fd654e44f912b3e2a0b111024b747cc7baccbd`, WAV fixture correction `ddb30f455daee9e8756314d0b1fef4034b53d4f2`, catalog format metadata `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`, archive traversal hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8` and follow-up hardening `de74dff450d68fe7cd0552cbd6f3e18f3d03377e` / `20648774b0077220029129a587eac7f92ec9ca88`.

## 2026-11-27 — PaddlePaddle combined-model image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddlePaddleManagedInferenceAdapter` for the official Paddle Inference combined-model layout on `linux/x86_64/generic/cpu`. The supported slice is deliberately narrow: local `inference.pdmodel` + `inference.pdiparams` plus `myagent-paddle-inference.json`, with an explicit image input/output name, NCHW dimensions, RGB/BGR preprocessing, mean/std/scale, output activation and optional labels. It uses the documented `paddle.inference.Config` / `create_predictor` / tensor-handle flow, leaves GPU disabled, applies a bounded CPU thread count and returns finite top-k classification scores. Model traversal, symlinks, file count/aggregate size, manifest schema, image bytes/pixel count, output size, deadline and concurrency are bounded; the child process is offline, isolated and cancellation-safe. Generic text generation, detection, training, GPU, macOS/Windows and arbitrary Paddle dynamic-graph loading remain unsupported and fail closed. No package/model acquisition or installation is performed. Registry inventory is now 22 implemented drivers and 8 deferred declarations across the unchanged 30 catalog identities. Source and registry tests are committed; developer-reported macOS validation: focused registry suite 34/34 PASS, compileall PASS and git diff --check PASS. Initial Ruff run found SIM113; the manual counter was corrected with enumerate() in commit 5a158a6ff11792b555ad49f213167fdacbe23057. Developer reran targeted Ruff against the fix: All checks passed. Real Linux CPU model-backed classification, model/preprocessing compatibility, dependency availability, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/Config/ModelConfig.html, https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/create_predictor.html and https://paddle-inference-docs.readthedocs.io/en/master/quick_start/python_demo.html.

Source commits: adapter `f9f6b65928e81d6c8074ebe62015124bcbdc3c7b`, registry `184f1c7b33d3a1ebdb797f9d3f8305f56f84cf6f`, tests `0ba2129c83fb30fecf42d132ecc178ecd3c37803`, source hardening `44dc7d9ab2e35a92886dadadedcb982a073632e3` and `af13adf3dfc8c1a95dc0916a5b05d8554ea80904`, catalog regression `aeae7a13a9bcb777e76acc334386711e22c9ea15`.

## 2026-11-27 — PaddleNLP local embeddings adapter (FOCUSED SOURCE VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddleNlpManagedInferenceAdapter` for local PaddleNLP `paddle` artifacts and the `embeddings` task on `linux/x86_64/generic/cpu`. It uses the documented PaddleNLP AutoTokenizer/AutoModel local-directory APIs; requires root-level `model_config.json`, `model_state.pdparams`, `tokenizer_config.json` and a tokenizer vocabulary asset; forces CPU; and performs attention-mask mean pooling over a rank-3 hidden state. It rejects generation-only controls, disables network-backed lookup, validates model metadata and tokenizer files, rejects symlinks, bounds aggregate model traversal/size, prompt, output, deadline and concurrency, and owns subprocess cancellation cleanup. Health checks verify imports and CPU device selection only, not model readiness. No package installation, model download/conversion, training, GPU or other host target is claimed. Registry inventory is now 21 implemented drivers and 9 fail-closed declarations across 30 catalog identities. Developer-reported macOS focused validation passed: 30/30 bundled-adapter tests, targeted Ruff and targeted compileall. Repository diff-check was not reported; real Linux model-backed embedding, dependency availability, model/tokenizer compatibility, vector quality, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddlenlp.readthedocs.io/en/stable/_modules/paddlenlp/transformers/auto/modeling.html and https://paddlenlp.readthedocs.io/en/stable/source/paddlenlp.transformers.auto.tokenizer.html.

Source/registry/test commits: adapter `3c4a4edfb59ff28b801519a8553d51ac9ba7d9b0`, registry `118afad6006a909acb31a8a6c0187a31ce204cab`, registry/catalog regression `421a404e9ebe08de85b34a43c427d962b6582d5c` and `8a040df02b4bcd59de51565d2959997d6815ba91`; follow-up artifact contract and safety commits `b1e81cf53733baaf9cf74c747795c6a3df01abcc`, `4cb7b45dfbef4ce408e8dfc6fa14e8a4a9680fed`, `4bd0d6fe7f23798548fd924c2b3f9dd240d03904`, `770b9fba61f3ab9539442c2572625ceec6c9b1cb`, `ce3bd9e9a00fbe663040ba8b6d64c8e7f44db47d`, `66aa8cd81c8f5b90768c11d8c25604b5ffd7f656` and `4787ef610b3b52ffa7ef0953439703b4991ac22c`. Latest adapter source commit: `4787ef610b3b52ffa7ef0953439703b4991ac22c`; latest validation/documentation sync commit: `49c11ec0f19972ef6731bfb61e52e5a377ee9135`.

## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry then had 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Developer-reported focused local validation passed: 35/35 adapter/registry tests, targeted Ruff, compileall and root diff-check. Model metadata/tokenizer compatibility and real embedding quality still require a model-backed smoke test. No package, model or Runtime is downloaded or installed.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

Current registry inventory after PaddleNLP registration: 21 implemented source-specific drivers and 9 fail-closed declarations across the unchanged 30-entry catalog. ONNX Runtime focused macOS source validation is PASS (38/38 tests, targeted Ruff, compileall and root diff-check); Linux model-backed inference remains unverified.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered `OnnxRuntimeManagedInferenceAdapter` for local BERT-style ONNX embeddings on Linux x86_64 CPU. It requires an existing app-managed Python venv with ONNX Runtime, NumPy and Hugging Face Tokenizers, plus root-level model.onnx/tokenizer.json/config.json. The driver enforces the token input and hidden-state output tensor contract, performs attention-mask mean pooling, runs offline, serializes inference, bounds resources/deadlines and terminates its process group on cancellation. The 30-entry catalog now has 16 implemented adapters and 14 fail-closed declarations. Developer-reported macOS focused validation PASS: 38/38 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real Linux model-backed inference and embedding quality remain unverified. Model-specific embedding smoke and operational acceptance remain unverified. No package/model/Runtime was downloaded or installed. See ADR-123 and docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md.

Source commit: `d38232de27c0e2c840e4e1e9041d3f87c58e83c9`; adapter tests: `d399612ed7e86c2edb3a26b4a0c7af031d1e1555`; registry composition: `38fbdf59f23a74338a99eb5646fbf7775771cad1`; registry regression tests: `21da10764d3162d7dff282a872201a0251d607cb`. Main tip before this documentation sync: `abccf3cc5bea8b330498365ac9f3408127d1d76f`.

---

## 2026-11-27 — ExecuTorch focused validation PASS

Developer-reported macOS validation against corrected main: 37/37 focused unittest cases passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics. This closes focused unit/regression, lint and syntax validation only. Real Linux model-backed generation and operational acceptance remain unverified. See docs/history/VALIDATION_LOG.md.

---

Developer-local unittest passed 37/37 tests and targeted compileall completed without diagnostics. Ruff reported I001 import ordering and B023 loop-variable binding in the ExecuTorch test module; both were fixed on main in commit 673cd96ae523368887ec3bd724088f7a1e137e8d. The supplied unittest/compile evidence predates this correction; rerun all three focused commands against corrected HEAD. Real Linux model-backed generation remains unverified. See docs/history/VALIDATION_LOG.md.

---
## 2026-11-27 — ExecuTorch Phase-I adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered `ExecuTorchManagedRuntimeInferenceAdapter` for local `.pte` text generation on Linux x86_64 CPU. It uses the upstream experimental Python LLM Runner bindings from an existing app-managed venv, requires exactly one root-level tokenizer, runs offline, and bounds prompt/output/deadline with process cleanup. The 30-entry catalog now has 15 implemented drivers and 15 fail-closed declarations. Focused Backend tests, Ruff and compileall passed on developer-reported macOS validation; real model-backed generation, `.pte` backend/delegate compatibility, Runtime provisioning, Desktop integration and operational acceptance remain unverified. No package/model/Runtime was downloaded or installed. Exact validation commands and limitations: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed focused test follow-up (FOCUSED LOCAL VALIDATION PASS)

The developer supplied the first post-syntax-fix focused unittest result: 28 passed, seven errors and two failures. On `main`, the seven subprocess test patches now target the inherited Transformers adapter module; DeepSpeed health checks prioritize the missing-executable reason before host rejection; the registry test now expects 16 deferred entries to match 14 implemented drivers across 30 descriptors. Correction commits: `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`, `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`. Developer-local rerun passed: 37/37 focused unittest tests, targeted Ruff and targeted compileall. Actual Linux CUDA model-backed inference remains unverified. Exact evidence and commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed test syntax correction (LOCAL VALIDATION PENDING)

Corrected `backend/tests/test_deepspeed_runtime_adapter.py`: the Linux/x86_64 host patch helper is now a `contextlib.contextmanager`, and all six call sites no longer use invalid starred context-manager unpacking. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`. Developer-local unittest, Ruff and compileall rerun remains pending; no PASS is claimed. Detailed evidence and commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed Phase-I single-GPU CUDA adapter (LOCAL VALIDATION PENDING)

Added and registered DeepSpeedManagedRuntimeInferenceAdapter directly on main. It supports only local Safetensors text generation on Linux x86_64 CUDA, one GPU, and GPT-2/GPT-Neo/GPT-J causal-LM architectures using documented DeepSpeed init_inference kernel injection. It requires an app-managed Python venv and validated local Transformers model artifacts, disables remote code and network-backed model lookup, and caps prompts at 8192 tokens and checks the model context window before generation; output/deadline/concurrency remain bounded with process-group cleanup. Health probing checks framework imports and CUDA availability only, not model readiness. The 30 catalog identities remain unchanged; DeepSpeed metadata now includes Safetensors. Inventory: 14 implemented drivers and 16 fail-closed declarations. Developer-local unittest, Ruff and compileall are pending; real Linux CUDA model-backed generation and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Source/test/registry/catalog commits: d1251d2ac0599289492c538085327afd994e3cd7, 5f3f50a1eb500c26812c779be50691738baf614e, 94e76d474d0b43cf182b18d2beaaf57f9101bb6d, a1c69094d5cd5b6e6b878b2b160b39e15b1fdfd4, e7087e761115ece7b16de0ffac76aababb07d000, add65b4e88c25039576db8b7ee33c22fd4e858c5, 5c482c14a8185126c7fe2fdab81ceef8777f28c6, 6583e29f80b7da681bdd237007b86166f1430aab. Final hardening commits: health probe 0b54038a559741b49db848cd42ba32abea2861b1; prompt/context guard 3a019aec9b99de91be6bffe8c822d4f314fb2f59 and 50181cccdf8073c5755de3f1255f4b6991afbc93; tests 9623b7ee9fb63559bf0eb6e7f0acc19e2fc9b8a1, 6aaba480a41d24f36388a5802ee2a798b3d549dc, 09b9a95f72c3dcc1cc0b635502ac0c6339b96041, 3f61d60d7b03f78fe5ea318bc707425e7f1f3e2f and f509715dfa656d8000f57955ef07f20f17d990b8. Validation commands and pending evidence: docs/history/VALIDATION_LOG.md.

## 2026-11-27 — TensorRT-LLM Phase-I offline CUDA adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered `TensorRtLlmManagedRuntimeInferenceAdapter` for local safetensors text generation on Linux x86_64 CUDA. It uses the current TensorRT-LLM Python `LLM` / `SamplingParams` API with the PyTorch backend, because the upstream 1.2 release removed the legacy TensorRT execution backend. The driver requires an app-managed Python venv and root-level `config.json`, `tokenizer.json`, and either one `model.safetensors` file or a validated sharded safetensors index. It pins model/tokenizer paths locally, sets `trust_remote_code=False`, forces offline Hugging Face behavior, disables TensorRT-LLM usage telemetry, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded and terminates the owned process group on timeout/cancellation. Health probing checks package imports and CUDA availability only; it does not claim model readiness. No package installation, model download, engine build, HTTP serving or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. The Backend declaration and Desktop catalog format metadata now both expose `safetensors` rather than the removed legacy `tensorrt` checkpoint format; the 30 catalog identities and UI layout remain unchanged. Developer-reported focused local validation PASS on macOS: 39/39 adapter and registry unittest cases passed, targeted Ruff reported All checks passed!, and targeted compileall completed without diagnostics. This validates unit/regression, lint and syntax only; real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified. Upstream API references: https://nvidia.github.io/TensorRT-LLM/llm-api/ and https://nvidia.github.io/TensorRT-LLM/examples/llm_inference.html; release migration: https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/release-notes.md.

## 2026-11-27 — Phase-I SGLang offline CUDA adapter source batch (FOCUSED LOCAL VALIDATION PASS)

Added and registered SglangManagedRuntimeInferenceAdapter directly on main. Inventory is now thirteen implemented drivers and 17 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only local safetensors text generation on Linux x86_64 CUDA, using an app-managed Python venv and root-level config.json/tokenizer.json plus a single safetensors file or validated sharded index. It uses the documented offline SGLang Engine API, disables remote model code, bounds GPU memory, generation/output/deadline and process lifecycle, and checks CUDA health without claiming model readiness. Focused adapter and registry tests are authored. Follow-up developer-local validation PASS: 31/31 focused unittest cases passed, targeted Ruff reported all checks passed, and targeted compileall completed without diagnostics. The timeout-test warning did not recur. Real model-backed Linux x86_64 CUDA inference and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Source commit: 8e797638a30513c9851205172e246cc79adba1d9; registry/documentation sync: 864f1fac3a3a1e0a595bf1cf1cce3e7f9119eae0. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I vLLM CUDA adapter source batch (LOCAL VALIDATION PENDING)

Added and registered VllmManagedRuntimeInferenceAdapter directly on main. Inventory is now eleven implemented drivers and 19 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only local safetensors text generation on Linux x86_64 CUDA, using an app-managed Python venv and config.json/tokenizer.json plus a single safetensors file or validated sharded index. It enforces offline loading, trust_remote_code=False, GPU memory bounds, generation/output/deadline limits, process-group cancellation and CUDA health probing; timeout failures map to the shared deadline taxonomy, and an explicitly empty CUDA_VISIBLE_DEVICES mask is preserved. The health probe does not claim model readiness. Focused adapter and registry tests are authored; developer-local unittest, Ruff and compileall are pending, so no PASS is claimed. No package, model or Runtime was downloaded or installed. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Transformers focused validation PASS

Developer-local macOS validation from backend/: `python -m unittest tests.test_transformers_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — PASS, 25/25 tests, zero skips/failures; targeted Ruff — PASS (`All checks passed!`); targeted compileall — PASS (no diagnostics). This closes focused adapter/registry unit-regression, lint and syntax validation only; real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. Source commits: adapter/dependency probe `5943c19f64da99e70f6f44e5a91be8ea218b8877`, `3374148e347c9b5c1c23605c63d5fe09c2591be1`; tests `5b677a3b35d486b4d1e7eb04119d339365cfbc40`; registry import-order correction `7ab1b8747c991f646ae940fba66e09412501397c`; registry regression `d34a66a26ada4d687b270c3c2b75ce3c430bf080`. No package, model or Runtime was downloaded or installed.


## 2026-11-27 — Phase-I Transformers CPU adapter source batch (FOCUSED LOCAL VALIDATION PASS)

Added and registered TransformersManagedRuntimeInferenceAdapter directly on main. Inventory is now ten implemented drivers and 20 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only safetensors text generation on Linux x86_64 CPU, using an app-managed Python venv and local config.json / tokenizer.json plus a single safetensors file or validated sharded safetensors index. It enforces offline loading, disables remote model code, rejects pickle weights and symlinked artifacts, and applies bounded generation/deadline/cancellation. Focused developer-local validation passed: 25/25 tests, targeted Ruff clean and targeted compileall without diagnostics. Real model-backed inference and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I MLC-LLM adapter focused validation PASS

Developer-local macOS validation from backend/:
- python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v — PASS, 23 tests passed, zero skipped or failed.
- Targeted Ruff over the MLC adapter, bundled registry and their tests — PASS, All checks passed!.
- Targeted compileall over the same four Python files — PASS, no diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation only. Real model-backed MLC generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. No package, model or model library was downloaded or installed. Inventory at that batch: nine implemented drivers and 21 fail-closed declarations. Details: docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I MLC-LLM adapter focused validation PASS

Developer-local macOS validation from `backend/`:
- `python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**, 23 tests passed, zero skipped or failed.
- Targeted Ruff over the MLC adapter, bundled registry and their tests — **PASS**, `All checks passed!`.
- Targeted compileall over the same four Python files — **PASS**, no diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation only. Real model-backed MLC generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. No package, model or model library was downloaded or installed. Inventory remains nine implemented drivers and 21 fail-closed declarations across the unchanged 30-engine catalog. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Phase-I MLC-LLM adapter source batch (LOCAL VALIDATION PENDING)

Added and registered `MlcLlmManagedRuntimeInferenceAdapter` directly on `main`. Phase-I inventory is now nine implemented drivers and 21 fail-closed declarations across the unchanged 30-engine catalog. MLC-LLM support is deliberately limited to `mlc` text generation on Linux x86_64 CPU, with an app-managed Python venv, root-level `mlc-chat-config.json`, and exactly one root-level precompiled `.so` model library passed explicitly to the documented `MLCEngine` API. This avoids model JIT compilation and all provisioning/acquisition in Phase I. Adapter and registry regressions are authored; developer-local unittest, Ruff and compileall remain pending, so no PASS is claimed. No package, model or model library was downloaded or installed. Details: `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Phase-I Piper TTS adapter source batch (FOCUSED LOCAL VALIDATION PASS)

The Piper source-specific TTS adapter is implemented and registered directly on `main`. Phase-I inventory is now eight implemented drivers and 22 fail-closed declarations across the unchanged 30-engine catalog. Piper is deliberately limited to local ONNX voices, text-to-speech and Linux x86_64 CPU; it uses the already-present Piper CLI and never downloads a voice or installs a Runtime/package. Focused adapter and registry regression tests passed locally: 20/20 unittest cases, targeted Ruff clean, and targeted compileall without diagnostics. Real model-backed Piper synthesis, model readiness, provisioning, Desktop integration and operational acceptance remain unverified. Details: `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Faster-Whisper focused Backend validation PASS

Developer-local macOS validation on the updated `main` source:
- `python -m unittest tests.test_faster_whisper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 20 tests run, 19 passed, 1 opt-in real-model smoke test skipped because the already-provisioned interpreter/model/audio environment variables were not configured.
- Targeted Ruff over `agent/inference/faster_whisper_runtime_adapter.py`, `agent/inference/bundled_runtime_inference_adapters.py`, `tests/test_faster_whisper_runtime_adapter.py` and `tests/test_bundled_runtime_inference_adapters.py` — **PASS**, output: `All checks passed!`.

This closes focused unit/regression and lint validation for the Faster-Whisper adapter plus bundled registry at the developer's tested checkout. It does **not** establish model-backed transcription, model readiness, package/runtime provisioning, Desktop integration or operational acceptance. No model/runtime was downloaded or installed. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Phase-I main-branch update: faster-whisper CPU driver and validation feedback

The `faster-whisper` source-specific driver is committed directly on `main` and registered as the seventh implemented driver at the time of its original change, restricted to `ctranslate2` + `automatic_speech_recognition` on `darwin/arm64/macos-arm64/cpu`. It uses an existing app-managed Python venv and root-level local CTranslate2 model artifacts; it does not install dependencies or download a model/runtime. Developer-local feedback: 20 focused unittest cases ran, with 18 passing, one failing (`test_rejects_non_venv_python`) and one opt-in model-backed smoke skipped because pre-provisioned artifacts were not configured. The failure was a test-contract mismatch: it expected `health_check()` to raise, although that API intentionally converts interpreter validation errors into an unhealthy `RuntimeInferenceHealth`; direct `_interpreter()` validation was not being asserted. The regression now checks the exception at `_interpreter()` and separately verifies the unhealthy health result. Ruff reported I001 and SIM117; both findings were corrected. The developer subsequently reran the focused unittest suite (20 tests: 19 passed, one optional real-model smoke skipped) and targeted Ruff (`All checks passed!`). This is source/regression validation only; the real model smoke remains unverified. The later Piper batch brings the current inventory to eight implemented and 22 deferred; Desktop catalog unchanged.

## 2026-11-27 — Phase I implementation status (ADR-123)

**Active focus: Phase I — Adapter Implementation.** The shared registry/lifecycle contract is present. Eight source-specific inference drivers are registered: `llama.cpp-cli`, `ollama`, `whisper.cpp`, `faster-whisper`, `mlx-lm`, `openvino`, `onnxruntime-genai` and `piper`. The other 22 catalog identities remain fail-closed declarations. Their descriptors now separate adapter implementation from installation: `adapter_state=deferred`, `deferred_reason=source_specific_inference_driver_not_implemented`, compatibility `execution_state=adapter_not_implemented`, and stable failure `ADAPTER_NOT_IMPLEMENTED`.

**Phase II — Runtime Acquisition & Installation** is separate and deferred. It owns official-source resolution, consent, provenance/artifact verification, dependency closure, managed provisioning/installation, activation, rollback and recovery. Existing acquisition code is preserved and is not invoked from Phase-I adapters.

The 30-entry Desktop catalog, cards and UI are unchanged. Adapter implementation, installability, installed state, activation, runtime health, model readiness and verified generation remain independent. Registry admission now rejects non-boolean implementation states, malformed/duplicate capability declarations, and deferred entries that claim executable support; focused regression tests were added. Local validation for this hardening change is pending because a local checkout could not be obtained in this environment; no PASS is claimed. Phase I is **in progress**, not complete. Local validation for the ONNX Runtime GenAI driver and its registry tests is pending; no test PASS is claimed.

Governing decision: `docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md`.
ONNX Runtime GenAI model preflight was hardened on main: required model artifacts must be root-level files; configuration/tokenizer JSON must be objects and are bounded to 4 MiB/64 MiB before parsing. Regressions cover nested-only artifacts, malformed metadata and oversized configuration. Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`. Local validation remains pending; no PASS is claimed.


---

The resolver is exposed through the authenticated GET /api/v1/native-inference/runtime-discovery/openvino/pypi/review endpoint. The endpoint derives the host target and Backend CPython major/minor from the running application; clients cannot select another target or interpreter version. It remains read-only and non-installable.

## 2026-11-27 — OpenVINO pinned PyPI wheel resolver (FOCUSED BACKEND VALIDATION PASS; PROVISIONING PENDING)

Added a read-only OpenVINO PyPI wheel metadata resolver and authenticated host-derived review endpoint for macOS arm64 / CPython 3.11–3.14. The pinned OpenVINO, GenAI and Tokenizers wheels are selected by exact platform/ABI filename contract; metadata and artifact origins, size bounds and SHA-256 metadata are checked. The result is explicitly non-installable and dependency-closure-incomplete.

Developer-local validation on macOS after pulling commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`: **27/27 focused unittest tests passed**, targeted Ruff returned `All checks passed!`, and targeted compileall completed without diagnostics. The test patch was isolated to the API module to avoid changing process-global Python version state. This is focused Backend source validation only; actual wheel byte verification, complete dependency closure, package installation, managed venv creation, UMRP admission, activation, Desktop integration and real inference smoke remain open. Exact evidence: `docs/history/VALIDATION_LOG.md`.
---

## 2026-11-27 — OpenVINO focused Backend validation PASS (OPERATIONAL SMOKE PENDING)

The developer validated the OpenVINO adapter and bundled registry on macOS after pulling source correction `eea25ad3d7544a7feac244af1ce2bff2528c8517`, at checkout `a12bade3f5f16d7d2b816822c3fc569888cc1953`: **16/16 focused unittest tests passed**, targeted Ruff returned `All checks passed!`, and targeted compileall completed without diagnostics. The prior registry composition defect is resolved at source level. This does not establish OpenVINO package provisioning, converted-model installation, Desktop integration, model-specific readiness or real generation smoke; those gates remain open. Full evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 OpenVINO GenAI CPU adapter source slice (LOCAL VALIDATION PENDING)

Added and registered a source-specific OpenVINO GenAI text-generation adapter for macOS arm64 CPU. It requires an app-managed Python venv and converted OpenVINO IR model artifacts, discovers installed device plugins through OpenVINO Core, and executes a fixed offline LLMPipeline entrypoint with bounded inputs/output/deadline and process cleanup. The adapter returns the managed inference completion/response fields expected by the existing dispatch route and parses the current GenAI DecodedResults.texts output. Only the openvino + text_generation contract and darwin/arm64/macos-arm64/cpu target are declared. Generic ONNX graph execution, macOS GPU/NPU, app-managed non-symlink venv provisioning, converted-model package/inventory integration, Desktop installation and real inference smoke remain open. Focused Backend tests, Ruff and compileall are pending. See docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Batch 2 MLX-LM driver focused Backend validation PASS

Developer-local output confirms 13/13 focused unittest tests passed, targeted Ruff returned All checks passed!, and targeted compileall completed without diagnostics on checkout 8dbc5e602a3e7eef7ef9bec9ffaac31bdca4e5c3. This validates the MLX driver and then-current bundled adapter registry source only. Real MLX package provisioning, real model generation smoke, Desktop installation and operational acceptance remain open. Full evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Batch 2 MLX-LM driver source slice (LOCAL VALIDATION PENDING)

Added and registered a source-specific MLX-LM text-generation driver, restricted to an app-managed Python venv on macOS arm64 CPU. It runs offline via a fixed Python entrypoint and enforces managed model-path checks, bounded generation inputs/output/deadline and process cleanup. Focused tests are authored but not locally executed. Package provisioning, Desktop installation, real model generation smoke and the other Batch 2 completion gates remain open. See `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 direct-upstream release review: focused Backend validation PASS

Developer-local Backend evidence now confirms **34/34 focused tests passed**, targeted `compileall` completed without diagnostics, and final Ruff rerun returned `All checks passed!`. The three Ruff import-order corrections are committed directly on `main`: `ca17f9af`, `737176b8` and `50b921a9`. Test and compileall evidence predates those import-only changes. Focused Backend validation is PASS; Desktop validation and operational Runtime installation/activation/probe/real-inference acceptance remain separate and open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 direct-upstream release review validation feedback

Developer-local Backend validation on the merged Batch 2 source reported **34/34 focused tests passing** and targeted compileall with no diagnostics. Ruff found four I001 import-order issues; these were corrected directly on `main` in commits `ca17f9af8ad353384801f3a11005695b12e79dbf` and `737176b8b35fa43931f3d5e08977fc0d5a3b0384`. The post-fix Ruff rerun is pending. The complete Backend validation remains open until that evidence is received; Desktop and operational runtime lifecycle acceptance are separate gates. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Provenance validation update

Developer-local report confirms 8 focused provenance tests passed, with compileall and diff-check producing no diagnostics. Two Ruff findings were corrected on `main` in commit `11680b517632000fcbe882ac8b894ec180f5d348`; post-fix Ruff validation remains pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Direct-upstream Runtime provenance model (SOURCE COMMITTED; 8 UNIT TESTS PASS; RUFF RECHECK PENDING)

On `main`, a frozen `UpstreamRuntimeProvenance` record now binds exact allowlisted repository/release/asset/target metadata to the downloaded byte count and SHA-256 evidence. It explicitly distinguishes a matching publisher-declared digest from a local-only digest and is always `upstream_release_metadata_only` / `installable=false`. The factory independently re-opens and re-hashes the downloaded archive, checking regular-file type and exact size rather than trusting only the downloader's returned digest field.

It does not fabricate signed Manifest v2 identity, enter the managed Registry, or authorize extraction/installation. Eight focused unit tests passed; compileall and diff-check produced no diagnostics. Ruff corrections are committed and final rerun is pending. See ADR-122 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama official release acquisition source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

On main, the existing official GitHub acquirer now admits only the exact Ollama standalone Windows x86_64 ZIP asset. Installer scripts/EXE, GPU variants, macOS packages and Windows ARM64 remain rejected. This is download-only: no extraction, UMRP install, activation, Desktop action or real inference smoke is included. Developer-local Backend validation remains pending. Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70, b103a1e97ad3117964874180fed8d3825cec547c, 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting). See docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Desktop Whisper acquisition repair: developer-local focused validation PASS

The developer pulled `main` through `9961baa16c8bad854c80de38cdb3a9423d64fbe0` and reported **127/127 focused Flutter tests passing** for NativeInferenceService, Managed Whisper ASR UI and Whisper service. Targeted analyzer completed with **83 info-level findings**, with no warning/error diagnostics in the supplied output; the remaining infos are confined to `native_inference_service.dart` and `native_inference_service_test.dart`, while the repaired screen has no reported diagnostics. Root `git diff --check` completed without diagnostics. Dart formatting was not checked. This resolves the prior screen parser/duplicate-method analyzer failure for the tested checkout but does not close real Runtime installation/activation or model-backed transcription. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Desktop Whisper acquisition source repair (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local testing on the pre-repair source checkout reported 127/127 focused Flutter tests passing, but `flutter analyze` exposed a malformed raw regular-expression literal and duplicate package-task method declarations in `native_inference_screen.dart`. The screen's syntax was repaired in source commit `e2162577033065eef5a5330d1821ad313f596dbe`. The one-file verified GGML chooser and dedicated Whisper task handoff are now represented once in the screen implementation. Do not treat the earlier passing tests as validation of this repair; formatting, focused tests, analyzer and `git diff --check` are pending rerun.

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Hugging Face catalog and Desktop now support acquisition of a managed whisper.cpp model: exact official repository and ASR metadata gate, root-level GGML artifact list with source digest/size, explicit one-file selection, existing `whisper_cpp` package-task handoff, and refresh of the Managed Whisper inventory after successful digest-verified completion. The existing pinned revision, metadata review, consent, downloader and model store are reused.

Source HEAD: `93d42ccc77d5f1a57e532ca792827157e17a3ad8`. Backend/Dart formatting, tests and analyzer for this slice are pending. The prior 128/128 Desktop test and clean analyzer report applies to checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`, before this acquisition change. Real Runtime installation/activation and model-backed transcription remain separate acceptance gates. Evidence/commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Managed Runtime candidate review UI: developer-local validation PASS

The Desktop Runtime-candidate review UI reconnection is locally validated on macOS at source checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`: focused Flutter tests **128/128 passed**, targeted analyzer **No issues found** (4 items), and `git diff --check` produced no diagnostics. A standalone Dart format check was not reported. Real Runtime installation/activation and model-backed transcription remain open; the Whisper acquisition source handoff is committed separately and awaits its own local validation.

Evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Managed Runtime candidate review UI reconnection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Native Inference screen again exposes the existing signed Runtime candidate review action for a selected model only after compatibility reports `installable=true`; review/install status and errors are visible. Existing explicit candidate approval, verified installation tracking and separate activation boundaries are unchanged. Inert tuning state and the reported analyzer cleanup items were corrected in source. Local Dart formatting, focused Flutter tests and targeted analyzer are pending; no PASS is claimed.

Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.

---

## 2026-11-26 — Whisper multipart test transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The transcription service correctly sends an `http.MultipartRequest` through `Client.send()`. The test previously used `MockClient`, whose handler receives a flattened `http.Request` after streaming, so asserting the original multipart type was invalid. Replaced that test transport with a focused `BaseClient` capture that inspects the multipart request before serialization while returning the expected streamed API response. Commit: `1b7e5db97d4a65d61ef037c2510e2de8b14cf369`. Local Flutter rerun remains pending; no PASS is claimed.

---

## 2026-11-26 — Whisper Desktop validation fixes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the audio picker to use the `file_picker` v12 single-file API (`FilePicker.pickFile()`), matching the pinned dependency and existing Desktop usage.
- Initialized the native local-backend authentication channel in the Whisper service tests and asserted the bearer header for both inventory and multipart transcription requests.
- Developer-local validation reported two service-test failures caused by missing test authentication setup and one analyzer error from the removed `FilePicker.platform` API. The source fixes are committed; the focused rerun is still required. Existing analyzer warnings/info outside these fixes are not claimed resolved.
- Source commits: `5668d778db8f76ef557cebb31b94e41bd332295b`, `4c1399d0b74ec3dc4542ef6e66769e16b4399b90`, `642171bef2b3041cfcf15dfa6a1cd49c003867b5`.

---

## 2026-11-26 — Managed whisper.cpp Desktop ASR workflow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop Native Inference now has a dedicated Whisper ASR section backed by the existing authenticated Backend API and NativeInferenceService: verified model inventory refresh, explicit model/audio selection, exact active-Runtime gating, transcription dispatch and transcript/error rendering. It reuses existing UMRP Runtime activation and introduces no parallel installer or model store. At the time of this entry, the panel used only already-managed models; the later 2026-11-26 acquisition handoff entry supersedes that limitation with explicit verified GGML artifact selection and managed download.

Scope is the Desktop interaction layer only. Flutter format, focused widget tests, analyzer and real model-backed transcription smoke require developer-local validation. The Runtime's currently declared host remains macOS 15+ arm64 CPU.

---

## 2026-11-26 — Whisper source metadata normalization fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hugging Face metadata review canonicalizes pipeline_tag hyphens to underscores. The whisper_cpp package gate and inventory now require automatic_speech_recognition, matching the actual review contract. Source commits: 2750d25184b71c16a892bc7cf4365f7e0430f33c, 3f0a9f01655537f69da6ca36e3dce5ece64a7a87, b2b97fd573137f99bbdcb35bec10fa24bbda6691. Local validation remains pending.

---

## 2026-11-26 — whisper.cpp request-level resource serialization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR API now serializes model hashing, temporary audio staging and Runtime dispatch through an app-owned one-slot semaphore, closes the upload and releases the slot on all paths. Commits: db0eea5db8cbfc567605cfde0cfdc5bfc0e5eb50 and 484bd1e366d9809050dc7f6cb5e2801840ca808a. Latest source commit: 484bd1e366d9809050dc7f6cb5e2801840ca808a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp concurrency bound (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-specific driver now serializes ASR to one in-flight subprocess per adapter instance, preventing concurrent Whisper model loads from exhausting memory. A focused concurrency regression was added. Source commits: a3d03439d7688cefba7722bb2e2b133c9cd69efe, a4b29e9a4e7bceb8d7e66d6a0752aaaee01a970c, 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Latest source commit: 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Local Backend/Desktop validation remains pending.

---

## 2026-11-26 — whisper.cpp host-floor enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR route now enforces the build-lock minimum host of macOS 15+ arm64 before reading the Whisper model inventory or dispatching. The unsupported-host regression was added in commit a1aa7253eba9f8f15d09c023c85b6c2adf45de1a; API gate commit 429347f0ff2105bad94de0770d7d5c7b947def76. Latest source commit for this slice: a1aa7253eba9f8f15d09c023c85b6c2adf45de1a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp Desktop client source sync (LOCAL VALIDATION PENDING)

Desktop NativeInferenceService now has authenticated model-inventory and multipart transcription methods. The first insertion was found corrupted during source review and was repaired in commit e08248b3411a19db2c1fa75bafb13c4d86b992ea before finalizing this slice. Follow-up source hardening includes no-follow model hashing/private audio staging (026a6b7f8e7cf8665ba2e4fdadbd45e5178c4b56) and official quantized model filename support (0c164c827f7d7a502d9c6993c871054000e3a6dc, 6f9d45537afb763ba6920d56cad06a2ca90aa5fd). The current implementation head for this slice is e08248b3411a19db2c1fa75bafb13c4d86b992ea. Backend and Desktop local validation remains pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp managed ASR API and model lifecycle slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now accepts only a source-pinned whisper_cpp model package from ggerganov/whisper.cpp, inventories completed digest-verified models, and exposes authenticated multipart transcription through the exact active whisper.cpp Runtime and its execution lease. Audio staging is temporary and bounded; model SHA-256 is rechecked before execution. Desktop NativeInferenceService now has Whisper model-inventory/transcription methods, and python-multipart is pinned in Backend requirements.

Implementation commits: b1e2bb3fbbf76c5a33e66a17947239aa79775d64, b1408791abbe9904404733e496f974ef5d3a1176, 07a4e119e8875a29e2d653127ed2a018c08f97a0, 05f830b007fcb90d228b85221365d2a2ae636a84, 68c762d1b3bdc9fca0d5ffc807cdcc45dffdf416, 9b890403edecd32ad737b92893b3dc6b49da8b2d, 47a32cca713f03f62e5ffcfa12f85b34baaf98bd, e466e33cff7eb08010ad870e53ce5b697792aeba, 7db33511f72638fd4451f442e4118af9a28639cb, 49cdc8a1f23abd4ce2587850f96087b1ae9e35d1, 19aa70c4b3fec4d45f225c1c4e3c6cc7713076e7, 23ed88f4c353959ab2ca5d62e4b56aaf1b92eccd, ffac0c89431bafd1262c8f139cb36d6fe6ad82e6.

Validation has not yet been executed locally for this slice. New focused tests, Ruff, compileall, Dart format/analyze and git diff --check are pending. Real signed Runtime installation/activation, actual model acquisition and transcription smoke remain separate gates. The Native Inference screen workflow is not yet complete. See docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp source-driver focused validation PASS

Developer-local macOS validation on `main` through `7724182081005258b47ae250e35e8a5eb6674d95`: targeted Ruff passed and 28 focused Backend unit tests passed. Targeted compileall and root `git diff --check` also passed in the preceding run. The adapter is source-validated, but not operationally accepted: authenticated ASR dispatch, managed model acquisition/inventory, signed Runtime installation/activation and real transcription smoke remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp adapter local validation update

Developer-local macOS report: **28/28 focused Backend tests passed**, targeted compileall passed, and repository-root `git diff --check` passed. Targeted Ruff identified one `RUF012` mutable class-attribute issue; fixed on `main` in `79cab3b8585fe791d7e279deae827eae6baf0d77`. Post-fix Ruff and focused test rerun are pending. Authenticated ASR dispatch, installation/model lifecycle and real transcription smoke remain incomplete. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 started: whisper.cpp ASR driver source slice

A source-specific whisper.cpp adapter is committed in the existing registry. It implements bounded CLI-backed ASR using the pinned upstream source and declares only macOS 15+ arm64 CPU. Registry dispatch remains fail-closed until authenticated ASR API/audio staging/model inventory/active lease integration is complete. Local validation and real runtime smoke are pending. See `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Current implementation state: Batch 1 native adapter lifecycle contract

**Implementation source commit series:** `613761db1d110cc8acb8321d8b0eed54d502ee7c` (core contract), `88d821619f91f579c7dacb0b46cab88a9e275099`, `3091f5608fa48db0c470ef0f91634691c9556acb`, `61c2721d585644b3eca2c261e027fa6e5552d5d0`, `039922d2393932f9238a41d75188e920e59a066c`, `afeb01fedf709bc866da2d71860f15c206dad288`, `c6d85a7d37098df86848c75488ae51a1d1a41789` on `main`.

The Batch 1 shared lifecycle contract is source-committed: common adapter health/readiness types and registry probes, model-readiness separation, stable failure taxonomy and reason-preserving resolution, bounded deadlines, cancellation propagation, and llama.cpp/Ollama health probes. Managed generic inference supports request deadlines up to 1800 seconds; managed Ollama is bounded to 600 seconds by its existing inference client.

**Validation:** developer-local macOS focused validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests, targeted Ruff, compileall and root `git diff --check` all passed. Real installed-runtime smoke and Windows execution remain separate gates. Do not treat GitHub Actions as acceptance evidence.

See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and the newest entry in `docs/history/VALIDATION_LOG.md`.

---

**Latest validation:** Developer-local macOS Batch 1 focused validation PASS on source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b` — 129 Backend unittest tests, targeted Ruff, compileall and root diff-check passed. Full evidence: `docs/history/VALIDATION_LOG.md`.

**Previous locally validated source baseline:** `main` at `54592f873d87860024fbe0daa540486ca74eacf2`. The Ollama managed native driver and focused source-level regressions passed developer-local macOS validation (156 tests, Ruff, compileall and diff-check); real runtime installation/activation and live inference smoke remain pending.

## 2026-11-26 — Current implementation: Ollama managed native driver

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The existing managed adapter registry now composes a source-specific `ollama` driver alongside `llama.cpp-cli`. The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Developer-local focused source validation passed on `54592f873d87860024fbe0daa540486ca74eacf2`; real Ollama installation and live inference smoke remain pending.

---

## 2026-11-26 — Adapter declaration scope clarification

The remaining 25 non-llama.cpp entries are fail-closed declarations only. Five source-specific drivers are registered (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO). Adapter state is independent of installation; no runtime files are downloaded or installed in Phase I, and the 30-driver goal remains incomplete.

## 2026-11-26 — Bundled inference adapter declarations committed (LOCAL VALIDATION PENDING)

The existing managed adapter registry contains all 30 catalog identities: llama.cpp-cli, the source-specific Ollama driver, and 28 fail-closed declarations. Ollama supports managed local text generation through an app-owned `ollama serve` process and an authenticated active-Runtime route; exact host and version checks are enforced. The 28 remaining declarations are not executable. Local validation and a real Ollama runtime/model smoke remain pending; this is not completion of the 30 native execution drivers. No runtime files, dependencies or models were downloaded or installed.

See ADR-121, docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md, docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

Source commits: d5e9ba8695b2bcbaddb21cae05f078b8d74fd7f3, 188f458164e1425e631ac325b13476769d8be8db, 707e90e3d25e56d4de18d3ca8a0412be56eade80, 24a4d5a96a5507c9be54a983ae3855b0dc73ac3d, d67dd64db5cc200d5a429c9564793dec69ac0a70, bd45929b93a69bc17a1e0d99d072a3cb5383d2a2.

---
## 2026-11-26 — Native adapter host-target registry slice locally validated

Developer-provided macOS validation on `main` HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`: focused adapter tests **10/10 PASS**, targeted Ruff **PASS**, targeted compileall **PASS**, and root `git diff --check` **PASS**. This validates only the exact host-target registry slice; Batch 1 lifecycle contract work remains open. No additional runtime or Windows support is claimed.

---
## 2026-11-26 — Batch 1 native adapter host-target registry foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing managed inference adapter registry now supports explicit exact host target declarations `(OS, architecture, ABI, backend)`, validated at trusted registration and exposed in adapter descriptors. `resolve_for_host()` requires an exact runtime/model-format/task/host match and fails closed when no host matrix is declared. Existing `resolve()` and llama.cpp registration remain unchanged. No additional runtime or new Windows/macOS support is claimed. Developer-local tests and static checks remain pending. See ADR-121, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`.

Source commits: `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

---
## 2026-11-26 — ADR-121: native adapters for 30 bundled inference projects (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted the Windows + macOS native-local execution architecture for the 30-entry Bundled inference engines catalog. The catalog is project identity metadata, not runtime support evidence. The existing managed adapter registry remains canonical; only `llama.cpp-cli` is currently registered. Each adapter must declare verified host targets, formats/tasks, local execution lifecycle, health, bounds and cancellation. Platform support is per-runtime and fail-closed. See ADR-120, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`. No additional adapter or platform support is claimed.

---
## 2026-11-26 — Remove Signed Runtime Extensions Desktop panel

The standalone Signed Runtime Extensions ZIP review / capability-grant / revocation panel has been removed from `NativeInferenceScreen`, and its dedicated Desktop widget file has been deleted. The import and panel invocation are gone. The adjacent Divider and the separate UMRPM signed Runtime candidate review / approval / installation UI remain unchanged. Backend Extension trust, consent APIs, state store, contracts and Runtime Extension lifecycle were not removed or modified.

Developer-local macOS validation on the matching source state:
- `flutter test test/managed_runtime_inference_section_test.dart`: **3/3 PASS**.
- `git diff --check`: PASS, no diagnostics.
- Targeted `flutter analyze lib/screens/native_inference_screen.dart lib/screens/managed_runtime_inference_section.dart`: **not clean**; it reported 3 warnings (unused `_runtimeConsentError`, `_runtimeConsentMessage`, and `_reviewRuntimeCandidates`) plus 3 info-level lints. These are recorded, not represented as a passing analyzer result.
- The user-provided diff confirmed only the screen import/invocation removal and deletion of `runtime_extension_consent_section.dart`.

Source commits on `main`: screen update `e9315f11f35733a663b09a8a2c562be7bcba3192`; widget deletion / resulting source HEAD `7c81315f480b116e89f56c1c2019169174c58f22`. No Backend consent or UMRPM install lifecycle code was changed.

## 2026-11-26 — Bundled Runtime catalog validation passed

The developer ran the focused Runtime catalog validation locally on macOS against main source HEAD `380c7b180081291222d4891b03cabfc8c735517d`. Both service and widget suites passed (6 tests total), targeted analysis reported no issues across the four catalog/service/widget/test files, and `git diff --check` completed without diagnostics. Dart format was not included in the supplied command output and is not claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — Bundled Runtime catalog loading isolated from widget-test scheduling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Bundled Runtime catalog JSON parsing and asset loading now live in `RuntimeEngineCatalog`, with a validated injectable loader on the widget. Widget tests load the real packaged asset once in suite setup, then inject the parsed immutable catalog into each widget instance; a separate service test verifies the packaged asset contains 30 unique records and rejects malformed documents. This removes repeated asynchronous platform-asset reads from individual widget-test fake-async lifecycles. No Runtime installability or managed lifecycle behavior changed. Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`. Local Flutter tests, formatter and analyzer remain pending. See Validation Log and Changelog.

## 2026-11-26 — Bundled Runtime widget-test synchronization correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The fixed 30-engine Bundled inference widget tests now wait for the catalog GridView through a bounded pump helper instead of `pumpAndSettle()`, which timed out while the indeterminate loading indicator kept scheduling frames. Production UI behavior is unchanged. Developer-reported pre-fix result: 1 test passed, 3 timed out; root `git diff --check` completed without diagnostics. Source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`. Post-fix local formatter, focused test and analyzer validation remain pending. See Desktop setup documentation, Changelog and Validation Log.


## 2026-11-26 — Move the fixed 30-engine catalog into Bundled inference engines (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now loads a fixed 30-entry official Runtime project catalog from an app-owned asset and renders it in Bundled inference engines, independent of model selection or a Discovery Runtime search. Each card reports Installed only when its declared managed Runtime ID exactly matches the installed Runtime Registry inventory; the only currently registered mapping is `llama.cpp-cli` → `llama.cpp`. All other entries remain Not installed unless a future exact mapping and managed installer are implemented. Every not-installed card shows an Install button, currently disabled because no source-specific managed installer is available; llama.cpp's existing direct-upstream path downloads an archive only and does not install it.

The Discovery Runtime Desktop section, widget and widget test were removed. Model compatibility, consent/installer lifecycle, activation, managed inference and the Backend Runtime Discovery API/contracts were not deleted. No parallel installer or Registry was introduced.

Source commits: catalog asset `4028fc8142b964946345e52a85500ce32b1c099b`; pubspec `8172a3a9614dd7452f872dea33ea74efc47e82b0`; Bundled UI `7eb2a092da506869dc3d86e0165194194735c85c`; widget tests `e428d3f9639697f6d06b02c2fa4aa10c74d22f4a`; screen removal `b84d11c31ec55598022aaa07135652b6f774ae06`, `c5795cc1636c608e9a1690a94768b0f46227ed7a`; Discovery widget/test deletion `d9b77dc2c53393987c6b5d9df98ed75f25a7e498`, `712667cd66a73cbe2a20e0ba77d9509517564177`.

Developer-local Flutter format/test/analyzer and root diff-check are pending. The UI migration does not establish that any additional Runtime is installable, installed, active or ready. See Desktop setup documentation, Changelog and Validation Log.

## 2026-11-25 — Runtime Discovery catalog expanded to 30 engines (LOCAL VALIDATION PENDING)

The existing official upstream Runtime catalog and model-scoped Discovery Runtime grid now cover 30 curated project identities. The API defaults to and permits 30 results, and Desktop requests the full catalog. The 30 records span language, general ML, ONNX, diffusion/image/video, speech, edge/mobile, serving and distributed inference. This is discovery-only: repository allowlisting does not verify release artifacts or establish host compatibility/installability/readiness. Only llama.cpp retains its existing registered direct-acquisition adapter; the other 29 remain discovery-only. Backend/Desktop local validation is pending. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, ADR-118, Changelog and Validation Log.

## 2026-11-25 — Official Runtime Discovery engines displayed as cards (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Discovery Runtime UI now presents every source-verified official upstream Runtime returned by the current model-scoped discovery response in a responsive grid of cards styled after Bundled inference engines. The current app-owned catalog contains nine official project identities: llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM and SGLang. Community search results and Runtime Extension descriptors remain outside the official grid and retain their existing provenance treatment. The existing llama.cpp acquisition action remains consent-gated; no other engine is made downloadable/installable by this UI change. Backend catalog, API, trust, compatibility and lifecycle behavior are unchanged.

Source commits: UI `7683541f48c8cf42f3774f13dfd9f4407756a910`; widget regression `fbdb4cc50260e5e3db85a50a738be45130af11a9`; callback type correction `97a03d2b5cb5fd2d52982d4d8d7a23ca9da4d195`. Developer-local Flutter format/test/analyzer and root diff-check are pending. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-25 — Batch 06 integration validation: developer-local PASS

After pulling `c3481b10fca7847ef54689bcbdf5cc2f19630d4d`, developer reported:
- Focused pytest across Debug acceptance, Release acceptance/preflight, Activation composition, and Backend lifespan: **36 passed in 0.79s**.
- Targeted compileall: PASS.
- Targeted Ruff: PASS (`All checks passed!`).
- Root `git diff --check`: PASS.

These are source-level integration and static-validation results. They do not close operational Batch 06: real signed Development manifest/artifacts, explicit replay provisioning, acquisition/install, live probes, activation/rollback, fresh-process recovery, and managed inference still require actual local evidence. Production Release acquisition remains fail-closed pending release-owned trust configuration and replay state.

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity: local tests PASS

Developer pulled through `b954bdf731aad25b17ab611febbb4cc17fecc71c` and reported:
- Ruff: PASS.
- `tests/test_runtime_batch06_debug_acceptance.py`: 10 passed in 0.15s.
- compileall: PASS.
- `git diff --check` passed on the prior revision before the fixture correction; a post-pull rerun remains outstanding.

The focused Batch 06 Debug acceptance harness is locally validated. This does not close the operational UMRP acceptance gates: genuine signed Development trust/configuration and replay checkpoint, real acquisition/install, activation/recovery/rollback, and managed inference remain unverified. Production Release acquisition stays fail-closed.

## 2026-11-25 — Batch 06 rollback test fixture correction

Developer-local run against the prior Batch 06 rollback identity commit: Ruff passed, compileall passed, root diff-check passed, but focused pytest found 1 failed / 9 passed because two test assertions used `self._Controller` rather than the module-level `_Controller` fixture class. Corrected both references in source commit `edaa9ba0e37de41060660e05fd2f5cce50cc5cac`. Validation Log and Changelog now record the observed results. **Post-fix local validation remains pending**; do not infer pytest success until rerun against the updated main.

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A source audit found that the Debug acceptance harness's rollback gate compared only Runtime ID/version, while `RuntimeActivationController.status()` exposes only those two fields. That was insufficient to prove restoration of the exact previously active artifact. The harness now resolves the active `RuntimeRecord` and compares target, package SHA-256, Manifest sequence/digest, candidate fingerprint, package directory, entrypoint and installation timestamp. Fresh-process Backend recovery emits and compares the same exact identity. A regression covers the false-positive case where Runtime ID/version remain unchanged but the artifact digest/fingerprint differs.

Source commits: `1337c6ba8a14b80ce23982348c80a4fa3038fab5`, `b44ba53c83903684d55096cecf7ce3615271480d`, `c43de362968dfdebde2d2e6a75c260dba1035066`.
Documentation commits: Validation Log `92d7ba647337c62d43e223b6761e851122ecf5f6`; Changelog `7e2b7479998a910bba2a374b41a040c6fffcd39d`; Native Inference Runtime Checklist `e1cff040b431c50554bd293399019bc832540640`.

**Validation: PENDING on developer macOS.** Ruff, focused pytest, compileall and root diff-check must be run against the latest `main`; no PASS is inferred from source commits. The production/Release trust configuration remains fail-closed. A real external Development public trust config and matching private signing key under developer control, plus explicit replay provisioning, are still required for actual activation/rollback/recovery acceptance. Private signing material must not be committed or shared.

Next: run the exact commands in `docs/history/VALIDATION_LOG.md`, then continue the signed Development Runtime install → activation → recovery → managed inference acceptance.

---

## 2026-11-25 — ADR-119 implementation slice 1: typed durable model-adapter binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing `RuntimeExtensionStateStore` now persists a distinct `RuntimeExtensionModelAdapterBinding` record. It binds the full active Runtime candidate including `candidate_fingerprint`, exact signed Extension identity, immutable ZIP package SHA-256, ABI, model format and task. Creation requires an active Runtime record, matching signed declaration and durable `inference.model_adapter` grant; revocation blocks new bindings. Existing schema-v1 state migrates in memory to schema v2 without dropping custom-protocol bindings. Regression tests cover persistence, consent/revocation, exact candidate/declaration matching and migration. Local macOS Ruff/pytest/compileall/diff-check are pending. No API bind route, execution lease, WASM prepare/finalize or managed inference execution is implemented. See ADR-119 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-25 — ADR-119 whitespace recheck PASS; model-adapter implementation remains pending

The developer confirmed a successful fast-forward to `356625a84c74299582609a13c8b7204466f83a34` and a clean `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` (no diagnostics). Modified and untracked local runtime/application data under `backend/data/` and `data/` was left untouched. This is documentation whitespace evidence only; it does not validate or implement managed Extension model-adapter execution. Next: inspect the existing durable binding store, Wasmtime invocation lifecycle, active Runtime controller synchronization and managed generation route before making a bounded implementation change.

## 2026-11-25 — Runtime Extension model-adapter execution design (ADR-119 ACCEPTED; IMPLEMENTATION PENDING)

The next Runtime Extension slice is now specified: `inference.model_adapter` is a constrained two-phase WASM pre/post-processing adapter around an existing trusted app-owned Runtime inference driver. It does not execute engines, access model files or choose executable/Runtime identity. Prepare/finalize use the existing no-import Wasmtime ABI in separate fresh instances; the host owns model paths, driver execution, exact active Runtime candidate identity (including `candidate_fingerprint`), consent/revocation checks and lifecycle synchronization. Typed model-adapter binding and `generate-managed` integration are not implemented yet. See ADR-119 and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.

## 2026-11-25 — Signed Runtime Extension model-adapter capability (FOCUSED MACOS VALIDATION RECORDED)

Added a separate `inference.model_adapter` capability. Its exact signed Manifest v1 may include `model_adapter` with ABI `myagent-model-adapter/1` and bounded supported-format/task lists. Backend admission rejects missing, malformed, duplicate or unpaired declarations; review exposes the verified support matrix; Desktop can explicitly grant/revoke the capability. Existing Manifest v1 packages without this optional field remain compatible. This is **not yet an executable managed inference adapter**. ADR-119 now defines the host-mediated ABI and security boundary; typed active-Runtime binding, registry integration and `generate-managed` execution remain the next implementation slice. No WASM host filesystem/network/process/model-file access is added.

Source commits: `f9bf80e586efd7645321e18dc4730a4203d712c5`, `a962887e67d01d13e29d28af373cef2dbd12d7ea`, `7079824bdb4d5281dd69181fcea68dabfe2a2dfc`. Developer-reported focused macOS validation: Backend Ruff PASS, 61 pytest tests PASS, compileall PASS, Flutter service tests 115/115 PASS, root diff-check PASS. Targeted analyzer reported 73 info-level findings; exit status was not captured. Managed Extension adapter execution remains pending. See ADR-111 and the Runtime Extension contracts.

## 2026-11-25 — Runtime Extension immutable package store (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

After explicit approval of a currently supported Extension capability, the exact signed Extension ZIP is stored once in a private, bounded, immutable SHA-256 content-addressed store under the Application State Root. Review and decline do not persist bytes. Binding and dispatch accept either the existing `package_base64` form or the stored `package_sha256` digest. Every use reloads and hashes the object, then rechecks current durable consent/revocation and re-admits the publisher signature, manifest and WASM module digest. The standard managed GGUF inference route and WASM isolation boundary are unchanged.

Store bounds: 65 MiB per archive, 128 objects, 256 MiB total; POSIX directories/files are 0700/0600. Objects are immutable and no retention/deletion policy is inferred. Source commits: `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`. Developer-reported macOS validation: Ruff PASS, 49 focused tests PASS (0.89s), compileall PASS. Initial `git diff --check` found an extra blank line at EOF; that whitespace-only issue is corrected in a follow-up commit and requires a final diff-check rerun. See ADR-114 and `docs/protocols/RUNTIME_EXTENSION_PACKAGE_STORE_CONTRACT.md`.
## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

## 2026-11-25 — native macOS arm64 CPU llama.cpp archive created; audit pending

Developer-reported native build/install succeeded: **331/331** Ninja steps and all enabled Tools installed. Builder created `/private/tmp/myagent-llama-v1.0.0-darwin-arm64-metal/runtime-all-tools-v2.tar.gz` (77 entries, 22,490,805 bytes; unpacked 66,528,009 bytes), entrypoint `bin/llama-cli`, builder-reported SHA-256 `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`. Independent audit, independent digest capture, extraction and CLI smoke are pending. No provenance/trust/release approval is claimed; T6 remains operationally OPEN.

---

## 2026-11-25 — llama.cpp builder focused tests PASS; native build pending

The developer reports `python -m unittest tests.test_build_llama_cpp_runtime` completed successfully on macOS: **5 tests passed**. This is unit-test evidence only; native CMake build/install, archive, independent audit, SHA-256 and CLI smoke checks remain pending. Next step is a fresh native macOS arm64 CPU build using new paths. T6 remains operationally OPEN; acquisition remains fail-closed.

---

## 2026-11-25 — macOS temporary-path assertion portability fix (LOCAL REVALIDATION PENDING)

The developer's focused test run after the all-tools build correction reported 4 passed and 1 failed. The failure was a raw-string comparison between macOS temporary-directory aliases (`/private/var/...` and `/var/...`). The test now compares resolved `Path` values. Test commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.

The revised test has not yet been rerun. Native build/archive/audit remain pending; no PASS is claimed. T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp enabled-tools install dependency correction (LOCAL VALIDATION PENDING)

The second developer-run macOS arm64 CPU build passed the five focused builder tests and all 277 Ninja steps, but CMake install expected an unbuilt helper library (`libllama-batched-bench-impl.dylib`) because the builder built only the CLI/server targets while all Tools install rules were enabled. The builder now builds the complete default target set with Tests and Examples disabled and Tools/Server enabled; regression coverage verifies the unrestricted build and build-scope report. The runbook now documents this dependency.

Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`; validation `13ecfbb4b1d8e291ca3e55041929bb4b633b978a`.

Latest local validation remains pending. No archive/digest/audit/CLI smoke PASS or trust approval is claimed. T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp native build install correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's native macOS arm64 CPU build compiled and linked all 277 Ninja steps, then failed during CMake install because `LLAMA_BUILD_EXAMPLES=ON` caused installation to request the unbuilt `llama-batched` example while the builder had built only `llama-cli` and `llama-server`. The builder now disables examples and explicitly enables tools; a regression test asserts the CMake configuration and build-report fields. The native runbook now requires a fresh build directory/output path after a failed partial build.

Commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`; test `fa897cc4e31f70aacaf373090620868ab5e90748`; runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`; validation record `4b60efc08d785eb1f9ec602199d6a861a6f9b54d`; changelog `33a0b817e526d04d6ca28d63da66db7cc429af21`; Project Context `33dd869dcc79bd95b0d81d98e7c4afedd8f883f6`.

**Validation remains pending:** no post-fix local unit-test run, runtime archive, digest, independent audit or CLI smoke result is claimed. Re-run the focused Backend test and native build with a fresh empty build directory and a new output path. T6 remains operationally OPEN; no trust or acquisition approval is inferred. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`.

---

## 2026-11-24 — T6 source follow-up commit

The Desktop managed-inference visibility gate was tightened to require `model_ready=true`, `readiness=ready`, `inference_adapter_available=true`, GGUF and `text_generation` before showing the prompt panel. Source commit: `785d9f240c5ab843ca6ff8ffdeefcd23469192aa`. Local validation remains pending; see the T6 commands in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T6 managed Runtime → adapter → inference (SOURCE WIRED; LOCAL VALIDATION PENDING)

The existing Backend managed generation route revalidates startup recovery, the exact active signed Runtime candidate, model compatibility and the app-registered adapter. Desktop now exposes a prompt/result panel only when `model_ready=true` for the supported `llama.cpp-cli` + GGUF + `text_generation` vertical, calling the existing managed inference service. No bundled or external-daemon fallback is introduced. Widget tests and docs are committed; developer-local Backend/Flutter validation remains pending. Real signed Development trust/replay, actual install/activation and model-backed inference evidence are still required; T6 is OPEN. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md`, `docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Native-only Runtime catalog focused validation PASS

Developer-local rerun after pulling the corrected assertion: `flutter test test/native_inference_service_test.dart` **115/115 PASS**; `flutter test test/discovery_runtime_section_test.dart` **10/10 PASS**; targeted Flutter analyzer reported 82 info-level diagnostics with no warning/error diagnostics in the supplied output (exit code not separately captured); root `git diff --check` **PASS**. Backend focused Ruff, 19 tests and compileall were previously reported PASS after the TypeError correction. Focused validation is closed for these scopes only. Runtime artifact download, publisher signature verification, signed UMRP candidate, install, activation, readiness and live inference remain unproven and out of scope.

---

## 2026-11-24 — Native-only Runtime catalog Desktop validation correction (LOCAL REVALIDATION PENDING)

The developer's NativeInferenceService Flutter suite passed 115/115. The Discovery widget suite exposed one stale test assertion: it expected `signed UMRMP candidate binding`, while the UI correctly renders `signed UMRP candidate binding`. The test-only typo was corrected in commit `e7880b80d42a7a177e1e205154155674fefe2cfb`; no production UI behavior changed. Targeted analyzer output contained 82 info-level findings and no warning/error diagnostics, but its exit code was not captured. Root `git diff --check` passed. Re-run both focused Flutter suites, analyzer and root diff-check on latest `main` before recording Desktop PASS.

---

## 2026-11-24 — T5 Desktop native-only discovery regression correction (LOCAL REVALIDATION PENDING)

The developer's focused Desktop run passed all 115 Native Inference service tests. The Discovery widget suite had two failures because tests still expected the obsolete “Install unavailable” literal, while the cards now render source-specific discovery-only explanations. The targeted analyzer output showed 82 info-level findings and no warning/error diagnostics; its exit code was not captured. The UI no longer emits stale Homebrew/package-manager wording for discovery records and explicitly states that catalog metadata does not authorize installation. Widget tests now assert the rendered discovery-only reasons and the absence of an Extension install action. Commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; tests `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`. Re-run both focused Flutter tests, targeted analyzer and root `git diff --check` on latest `main` before recording PASS.

---

### Runtime catalog validation correction (2026-11-24)

Developer ran the focused Backend suite: 19 tests passed; `compileall` passed. Ruff reported one TRY004 issue at `backend/agent/inference/runtime_discovery.py:43`; it was corrected to `TypeError` in commit `ddb8bd2087abab8ef81092ec7fc8c55ad6e9878a`. Post-fix local Ruff and regression validation remain pending.

## 2026-11-24 — Native-only Runtime catalog integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

MYAGENT Runtime Discovery now loads its nine exact official upstream Runtime project identities from the versioned `backend/agent/inference/runtime_discovery_catalog.json` rather than a Python hardcoded tuple. The existing authenticated, model-scoped Desktop discovery API remains the integration boundary; bounded public GitHub search continues to return unverified community sources separately. Homebrew formula discovery and the Runtime Discovery Homebrew installation endpoint were removed. The catalog policy is native host packages only: no Docker/container engine or external package manager is invoked. Exact GitHub Release metadata remains read-only and is not installation authorization. ADR-118 and the Runtime Discovery contract record the decision. Local Backend/Desktop validation is pending; no download or real install is claimed. Source snapshot: `e40fe356c61f3f48ab6982773663d7700b7d4ac7`. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, `docs/architecture/ADR-118-native-runtime-catalog.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T5 Real installable Candidate binding (BACKEND VALIDATION PASS; OVERALL T5 OPEN)

T5 source now connects the exact Downloaded Models source selector to the current signed UMRP v2 candidate review path and rechecks that selector plus exact signed Manifest/candidate identity at approval time (ADR-117). The Backend reuses the T3 inventory resolver, approved-root inspector, signed compatibility profiles and measured host target; it creates a review session only when the exact signed Manifest sequence/digest plus runtime/version/target/candidate-fingerprint tuple matches a current signed catalog review and both installability and registered inference-adapter gates are true. Desktop forwards and verifies source kind/model/revision/artifact/task and binds approval to that complete selector. The existing one-time consent, fresh signed-manifest/replay/candidate revalidation and UMRP installer remain authoritative.

Ollama daemon-owned payloads remain outside managed UMRP installation. Homebrew remains system-managed. Extension discovery remains non-installable until real publisher-signed descriptor envelopes and release-owned descriptor trust are available; no trust material or signatures are fabricated. Installation remains inactive and does not imply activation or readiness.

**Status:** T5 implementation and regression tests are committed to `main`; latest T5 code/test correction is `5a38ebf6e2d4c702cc18c5a6c4bbb3d41ba9f283` (earlier implementation commit `aad23fc4f4466d924ad672e0fa90ede2c33c7708`), and ADR-117 is `5620a3726fad8bacada3547ad364c745caf9082d`. Developer-local Backend focused validation on source HEAD `28982dbde` is now PASS: Ruff clean, 127 focused unit tests passed, and targeted compileall completed without diagnostics. Overall T5 remains OPEN / NOT ACCEPTED pending Desktop Flutter tests/analyzer, root `git diff --check`, and genuine signed Release candidate evidence; current acquisition/trust inputs remain fail-closed. No real installation, activation or readiness is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery (FOCUSED DESKTOP VALIDATION PASS)

T4 Unified Discovery source is committed on `main`, including the follow-up UI wording correction at `44a77db7b6783ed914f5f6caced080b5f3c38064`. Developer-reported local validation passed: Discovery widget tests **10/10**, Native Inference service tests **112/112**, targeted analyzer **78 info / 0 warnings / 0 errors**, and repository-root `git diff --check` with no diagnostics. Formatter-only local changes were reverted; no formatter change remains in the Desktop source.

**Status:** T4 is accepted within the focused Desktop Unified Discovery scope. Legacy and Runtime Extension records remain represented in the shared discovery flow; provenance, trust and host compatibility remain distinct, and Extension discovery does not authorize installation. This is not full application/E2E or managed Runtime install/activation/readiness/inference acceptance. The next Local AI Setup task is T5 — Real installable Candidate binding. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-11-24 — T4 Discovery UI follow-up (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local validation exposed two Discovery widget assertion mismatches: legacy-only results expected the upstream-specific heading, and the Extension card expected canonical UMRMP wording. The UI now selects “Upstream Runtime results” for legacy-only records and “Unified Runtime results” when Extension records are present; the Extension explanation uses “signed UMRMP candidate binding”. Follow-up commit: `44a77db7b6783ed914f5f6caced080b5f3c38064`.

The preceding local run reported Native Inference service tests **112/112 passed**, Discovery widget tests **2 failures**, and targeted analyzer **78 info / 0 warnings / 0 errors**. These results predate the follow-up source commit. Re-run formatter, both focused tests, targeted analyzer and root `git diff --check`; T4 remains OPEN until the new source is validated. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop unified Runtime result-card block contained 22 literal escaped-newline sequences inside Dart expressions, causing the reported parser cascade and secondary type diagnostics. The block is repaired and formatted in `desktop/lib/screens/discovery_runtime_section.dart`. The shared list retains Legacy and Runtime Extension provenance; Extension trust/compatibility remain distinct and Extension discovery records remain non-installable. Existing service/widget regressions cover merge behavior, Legacy fallback when Extension discovery is unavailable, and Extension provenance/non-installability.

Commits: `9d1fc062b21cae4f09c88d6d268ad63d79a8d637`, `c86d2dd26bad9c9303ab7efc6f15290af372d206`. Developer-local Dart format, focused Flutter tests, analyzer and diff-check are pending; no T4 PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---


---

## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T3 source changes are committed on `main`: model compatibility requests now preserve exact Hugging Face/Ollama/local-file source identity and resolve it against Unified Model Inventory; managed artifacts are inspected through the approved-root bounded inspector; runtime profiles come only from the current verified signed Manifest v2 catalog and are matched against the measured host target. The API exposes `compatible`, `incompatible`, `unknown`, and `requirements_incomplete`. Ollama daemon-owned models remain `unknown` for UMRP managed-runtime recommendation. Adapter availability, installability, installation, activation and readiness remain separate. Desktop sends source identity and displays the recommendation outcome while keeping install review gated on an exact installable signed candidate.

**T3 implementation source snapshot:** `main` at `ae455d57797b9e9f052ff8de774a7ef3ff74f310` before the documentation-only sync; this is not a validation PASS. The focused developer-local validation suite is recorded as pending in `docs/history/VALIDATION_LOG.md`.

**Status:** implementation committed; developer-local Backend Ruff/unit/compileall and Desktop format/Flutter tests/analyzer/diff-check remain pending. No T3 validation PASS is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`. T4 remains next after T3 local validation passes.

---

## 2026-11-24 — T2 source-aware model handoff validation PASS

Developer-local validation on `cb3f35e0384deabe881092f539fd168e27b3eb2d`: Desktop formatting passed; `native_inference_service_test.dart` passed **109/109**; targeted analyzer reported **83 info-level findings and zero errors/warnings**; Backend Ruff passed; focused Runtime Discovery + Model Inventory tests passed **30/30**; targeted compileall and both `git diff --check` invocations completed without diagnostics.

**Status:** T2 — Downloaded Models → Runtime Discovery source-aware handoff is accepted for the scoped Hugging Face/Ollama/Local File entry flow. T3 — Compatibility-backed Runtime Recommendation is the next task. This does not establish compatibility, installability, trust, installation, activation, readiness or end-to-end inference. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

---

## 2026-11-24 — T2 Desktop validation findings and targeted fixes (VALIDATION STILL OPEN)

Developer-reported local results on the pre-follow-up Desktop revision:
- `flutter test test/native_inference_service_test.dart`: **PASS, 109/109 tests**.
- `dart format --output=none --set-exit-if-changed` reported that `lib/services/native_inference_service.dart` and `test/native_inference_service_test.dart` need formatting. Because `--output=none` was used, neither file was rewritten.
- Targeted `flutter analyze`: **FAIL, 2 errors**: undefined `_searchController` in `native_inference_screen.dart`, and removed `FilePicker.platform` API in `runtime_extension_consent_section.dart`. Remaining findings were info-level lints.
- `git diff --check 0ce3db915148d4c7ba2896e7e21cb17910ea4b37..HEAD`: no diagnostics.

Follow-up source fixes committed directly to `main`:
- `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`: refresh Runtime Discovery with the empty query instead of referencing a search controller owned by the extracted child section.
- `e3705aaa15834a65bdcdf71e841da37b223d88d6`: migrate Extension package selection to the `file_picker` v12 `FilePicker.pickFile()` API and its nullable single-file result.

The 109 passing tests predate these two fixes and do not validate them. Re-run formatting, the focused test suite and targeted analyzer after pulling these commits. Backend T2 validation is also still required. **T2 remains OPEN; do not start T3.**

---

## 2026-11-24 — Repair Desktop Native Inference service for Local AI Setup T2 (SOURCE COMMITTED; DESKTOP VALIDATION PENDING)

The historical healthy Desktop service baseline was identified at commit `67fd1792452106a8abf9e1ab9c0177cb677a24f3` (3,691 lines; unique method declarations). The later Runtime Extension consent insertion left a truncated regular expression and repeated service method blocks; the pre-repair `main` file contained 6,649 lines and duplicate declarations.

Restored the service from the healthy historical baseline, then reapplied only the source-aware Runtime Discovery client contract: required `source_kind`, optional exact `revision` (up to 71 characters for Ollama SHA-256), `artifact_id` and canonical `task`, plus response identity checks. Reconstructed the Runtime Extension consent service methods required by the existing Desktop consent screen and regression suite, without retaining duplicated service tails.

Commits:
- `d69438cb4a16edd9b8ab4dc14bc7f1254b008646` — restore healthy Native Inference service and reapply source-aware T2 client.
- `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd` — add task-forwarding and source-kind response-mismatch Desktop regressions.

Static repository review confirms one declaration per service method, all NativeInferenceService references in the two affected screens and focused test file resolve, and the test file contains seven source-aware Runtime Discovery cases plus six Runtime Extension consent cases. These are source inspections, not executed Flutter validation.

**Status:** T2 remains OPEN. Developer-local Flutter test, analyzer, formatter and diff checks are required before acceptance. T3 must not start until those checks pass.

---

## 2026-11-24 — PRIORITY BATCH REGISTERED: Local AI Setup — Model-to-Runtime Integration Audit & Completion

**Priority:** Current Local AI Setup integration priority. Track: [GitHub issue #339](https://github.com/MiladShzDev/workflow/issues/339).

**Execution order (do not reorder without an evidence-based dependency reason):**
1. **T1 — Unified Model Inventory Contract:** audit and define one source-aware inventory contract for Hugging Face and Ollama; include stable model/source identity, revision, format, architecture, task, artifact references and inspection/validation state. Include models present only in the Ollama daemon. Unknown metadata remains unknown.
2. **T2 — Install engine entry flow:** preserve model ID, source kind and task from Downloaded Models into Runtime Discovery for both providers; handle stale model references, unavailable Ollama daemon and incomplete metadata.
3. **T3 — Compatibility-backed Runtime Recommendation:** derive recommendations from inspected model requirements and measured host capabilities; expose compatible, incompatible, unknown and requirements-incomplete outcomes.
4. **T4 — Unified Discovery:** converge Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable flow without erasing provenance, trust or installability distinctions.
5. **T5 — Real installable Candidate binding:** map discovery results only to exact, trust-verified candidates with immutable artifacts, target and dependency closure; use signed Manifest v2, explicit consent and UMRP for installation.
6. **T6 — Managed Runtime → Native Adapter → Inference:** connect install, Registry publication, activation, health/readiness and the matching native inference adapter; keep Installed, Active and Ready distinct.
7. **T7 — End-to-End acceptance:** validate Hugging Face and Ollama from model acquisition/discovery through real inference, including preinstalled Runtime, incompatible Runtime, untrusted candidate and install/activation/readiness failure cases.

**Acceptance:** both model sources must reach actual inference through the managed lifecycle; search visibility or Homebrew system installation alone is not acceptance. Discovery, trust, compatibility, installability, installation, activation and readiness remain separate states. No fabricated signing keys, signatures, manifests or artifact digests.

**Execution discipline:** repository/context and contract audit precedes implementation; each task receives focused regression tests; final acceptance requires local validation evidence. After validated milestones, sync domain docs, validation log, changelog, project context and this root index. Do not expand Connector/Adapter catalog work unless the integration audit proves it necessary.

**Current status:** T1–T4 are accepted within their documented focused scopes based on developer-reported local validation. T5 — Real installable Candidate binding is source-implemented on `main`; its focused Backend validation slice is PASS (Ruff, 127 unit tests, targeted compileall) on source HEAD `28982dbde`. Desktop service structural recovery is committed as `ecff22273300576949a79b8ad6e0e88b2bcaeb25`; developer-local focused Flutter tests passed 125/125; targeted analyzer reported 83 info-level lints and no error/warning diagnostics in the supplied output; root `git diff --check` passed. Formatting was intentionally omitted; analyzer exit code was not captured. Overall T5 remains OPEN; genuine signed Release candidate evidence is not currently available because checked-in acquisition/release trust inputs remain fail-closed. Extension discovery has no publisher signature envelope, and Ollama daemon payloads remain outside managed UMRP. Do not proceed to T6 acceptance until the remaining T5 gates are satisfied.

---

## 2026-11-24 — Host Collector / Runtime Extension Discovery integration (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Added the authenticated read-only Runtime Extension discovery endpoint. The existing SystemProfiler feeds the HostCapabilityInventory mapper and descriptor target/dependency/requirement resolver. The app-owned source registry now includes the first official connector for the pinned llama.cpp GitHub Releases source. The connector converts stable-release assets with upstream SHA-256 metadata into unverified Descriptor v1 records; it never promotes source metadata into signature trust or installability. The Host Collector/Discovery/Resolver slice passed developer-reported focused Backend validation (Ruff, 30/30 tests, compileall). The new connector slice is source-committed and local validation is pending.

This closes the Host Collector/Discovery application-wiring slice and adds the first official source connector only. Additional official connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion and installer execution, live inference dispatch, the four managed adapters, Desktop E2E and real Release trust provisioning remain open. See `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

Developer-reported local validation on the corrected main revision: targeted Ruff passed; `tests.test_runtime_extension_resolution` passed **13/13**; targeted `compileall -q` completed without diagnostics. This verifies the import-order correction and closes the focused pure-mapper lint/unit/compile gate. Live host collector/API wiring, production connectors, descriptor trust, Manifest v2 mapping, managed lifecycle, inference and Desktop integration remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension resolution mapper import correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-local validation reported one Ruff I001 import-order issue in the new resolution test module. The focused suite passed 13/13 and targeted compileall completed without diagnostics before the correction. The test import block has now been reordered in commit `b7ee93dd021d8665cd03a78ee388dd9ec4a2b89c`; runtime code is unchanged. Revalidation on corrected HEAD is pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension host-inventory mapping foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure mapping boundary from measured `SystemProfile` values into `HostCapabilityInventory`. It normalizes OS/architecture aliases and reports measured RAM, storage and GPU memory in bytes/GiB while requiring explicit ABI and accelerator/backend inputs. It deliberately does not infer hardware capabilities or claim to be a live host collector. Regression tests cover measured-value mapping and unsupported architecture rejection.

Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.

Local Ruff, focused unittest and compileall are pending. Exact commands are in `docs/history/VALIDATION_LOG.md`. The live host collector/API wiring, trusted descriptor catalog, executable install-plan mapping and signed Manifest v2 integration remain open.

---

## 2026-11-24 — Runtime Extension focused Backend validation PASS

Developer-local validation of source commit `fe39ca8a4e07ff4be13e699eb82b47a45e46d932` is confirmed: targeted Ruff clean, focused Backend unittest suite **57/57 PASS**, and targeted `compileall` completed without diagnostics. This is focused validation, not full Backend/Desktop or signed Extension end-to-end acceptance. Detailed commands and scope are recorded in `docs/history/VALIDATION_LOG.md`; project status is synchronized in `docs/00_PROJECT_CONTEXT.md`.

---

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

Corrected the two reported Ruff findings in the Runtime Extension release module and API tests. The change is limited to import source/order and does not intentionally alter runtime behavior or API contracts. Developer-provided pre-correction evidence was 57/57 focused Backend tests and successful targeted compileall; Ruff reported UP035 and I001. Revalidation on this corrected source is pending. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-11-24 — Runtime Extension durable authorization and dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Batch 3 source now includes durable consent decisions, permanent Extension and capability revocation tombstones, exact package-identity capability grants bound to the publisher signing-key ID, exact Runtime ID/version/target bindings, and a signed Extension protocol dispatcher. Dispatch requires the bound managed Runtime to be active and re-verifies the signed manifest and module digest before invoking the sandbox. The dispatcher is registerable through the app-owned ManagedRuntimeInferenceAdapterRegistry; no descriptor/model metadata can inject dispatcher code.

The bounded state file lives under the existing Application State Root, uses the managed Runtime cross-process lock, private atomic writes and fsync, and stores authorization metadata only (never module bytes or secrets). Revocation blocks future dispatches but does not forcibly stop an in-flight guest call.

Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24, 05fc6cadf5f876a7b6a6a9481ac33927a65acac7. Developer-local Ruff, focused tests and compileall are pending. The dispatcher still requires explicit application composition. No HTTP consent endpoint, automatic FastAPI startup wiring, Manifest v2 mapping or complete Batch 3 acceptance is claimed. See docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md, docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md and ADR-111.

## 2026-11-24 — First official Runtime source installer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Universal Runtime Discovery flow now includes a first source-specific installation path for macOS Homebrew core:
- Exact app-owned runtime IDs: `homebrew:llama.cpp`, `homebrew:ollama`, `homebrew:whisper-cpp`, `homebrew:openvino`.
- Backend revalidates formula name, tap, stable version and enabled/deprecated state through the official Homebrew Formula API.
- Desktop presents an explicit installation confirmation and calls the authenticated local Backend endpoint. The Backend invokes the bounded Homebrew executable with a fixed argument vector; no client-supplied URL, formula, filesystem path or command is accepted.
- Homebrew handles its own package integrity and dependency installation.

This is a **system-managed installation**, not a UMRMP-managed Runtime. The result is deliberately not registered in the managed Runtime Registry and is not marked active, model-compatible or inference-ready. Homebrew must already be installed. Windows/Linux, direct GitHub Release adapters, managed Runtime registration/activation, and additional Runtime sources remain open.

Source commits: `8df3f98968b829a167783bb5eace4a3e0ccd5559`, `f7795b42783975d8e41ef5a8fb9af0f2fa5713a8`, `0163ec4a50dd4891117e0a18b5cdfa704b7d3e71`, `99668aecbd0c670a33cea6a424b9a2c89362dd38`, `8ddead648b353c6a4e648648f151405e07986601`.

**Validation:** developer-local Backend tests, Ruff, compileall, Flutter tests and targeted analyzer are pending. No local PASS or real installation/activation/inference acceptance is claimed.

## 2026-11-24 — Existing UMRMP install path: Debug configuration handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Repository audit confirmed that the existing model-scoped review, explicit consent, durable install operation, Runtime Manifest v2 downloader/installer, inactive Registry publication, activation, signed probes and rollback are already connected. The missing Debug integration was the trust-config handoff: macOS Runner previously read only the bundled resource, which is intentionally `{}`.

Source changes reuse that same path:
- macOS Debug may read an explicit external `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH`; the bounded reader rejects symlinks, non-regular/oversized files, app-bundle-contained files and trust domains without the `myagent-debug-` prefix.
- Release behavior remains bundle-resource-only and never inherits a caller-supplied trust config.
- Backend Debug mode independently enforces the Development Trust Domain. The approved install path now reuses the same canonical acquisition-context initializer as review/activation.
- Native Inference status reports whether the validated config and pre-existing replay checkpoint are available, without fetching a manifest or mutating state.

Setup and local commands are recorded in `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`. This change does not supply a signing key, signed manifest, artifact hosting, dependency closure or signed probe policy. It does not claim that an actual Runtime can yet be installed until those real Development release inputs are available.

**Validation:** pending developer-local Runner XCTest, Backend focused tests/Ruff/compileall and Desktop focused tests/analyzer. No runtime installation, activation, readiness or inference PASS is claimed.



## 2026-11-23 — Universal Runtime Discovery Desktop focused validation PASS

Developer-reported local validation on `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`: the focused Flutter suites `test/native_inference_service_test.dart` and `test/discovery_runtime_section_test.dart` passed **108/108**. Targeted analysis of `native_inference_screen.dart`, `native_inference_service.dart` and `discovery_runtime_section.dart` reported **62 info-level diagnostics, with no warnings or errors**. The two prior widget-test failures were addressed by scrolling the install button into view before tapping and accounting for the intentional project-name/vendor duplicate label. Dart formatting is not a gate. This PASS is limited to the reported focused Desktop checks; signed Runtime acquisition, installation, activation, model readiness and end-to-end inference remain unaccepted/open.


### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.


### Universal Runtime Discovery Ruff import-order follow-up (2026-11-24)

Developer-reported focused Backend tests passed 10/10. Ruff continued to report two I001 import-order findings after the first attempted fix; the exact ordering has now been corrected (standard-library `import` statements before `from` statements). Final Ruff recheck is pending.


### Universal Runtime Discovery lint correction (2026-11-24)

Developer reported focused Backend tests passed 10/10 and compileall completed without diagnostics. Ruff initially failed with two I001 findings and one SIM117 finding. The three exact findings have been corrected in source; re-run focused tests and Ruff after pulling the correction. Final lint PASS is pending. No Desktop validation or Runtime installation acceptance is claimed.
## 2026-11-23 — Universal Runtime Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A new authenticated, read-only Runtime Discovery path is connected to Downloaded Models. The Backend revalidates the handed-off model ID against the managed model inventory and returns bounded model context (format, inspected architecture when available, trusted task metadata when available, source kind and size). Runtime discovery is not blocked when the model task is unknown; compatibility assessment remains unavailable until task metadata is reliable.

Current upstream sources:
- GitHub public repository search, with exact upstream repository allowlisting for recognized projects. Public community repositories remain visible but are explicitly marked unverified.
- Homebrew Formula API for the currently allowlisted inference formulae: llama.cpp, Ollama, whisper.cpp and OpenVINO, including stable formula version and package metadata.
- Hugging Face Hub and Ollama Library remain model-catalog sources, not general Runtime binary catalogs. They are not misrepresented as Runtime registries.

Security boundary: all upstream discovery records are non-installable. Discovery does not download or execute binaries and does not create a trusted Runtime candidate. Installation still requires an app-owned installer adapter, exact signed immutable package/dependency closure, signed probe policy, trust/replay validation and explicit consent. GitHub public search rate limits and partial source availability are surfaced as source status.

Source commits: 3cf5c62e9ec1cfea5fca7b22b826b11067452857, df66d014e801f8d1a5b0e43d4baec2540d07aa52, b2354141192d13a7308fb981c4d52b1531077636, 8e9af615873784c3e0e4098af648a2bc1d49eaf2, b050b114c3558d48e69568bedaa4e560781cd7c5, 752fef8f7e96070151948e771cf05d5f1f9d0c89, a6506bdb78eb96175f6f38b12fcfaca0c3971959, 100deb60ca36ebc4507859db9ff06962b869fd1b, b35c3ef74f562d6f7faaddd9f5e013499ac0648d, 2fbf81570b92510a57024190166d2b714fb0fd95, 0937dc1919f309e5ea5e5a73fc21f0dfd58ecc4b, 32dcbb4f05452239d3e8ae251337b53db17449b0, 6f07386889ab34a5048758906ec70f8435885649, 93c3264fcac70a637d9a150d4b6c72aa81a510a6, a0a9124d117d849e5efb5f09aa7cc1f3540866db, d49e5d72f4412e95a1f0d8058026182cc2ba47e7, a5700b15d1b3fb9a69c456ec8dfbd4b4ff6ab75f, 65e09e797a648c84ce5620f4266e990b0aac1a7c, da27508ca308ffd7f40b02c53de33a53410938a6, 87a596277e6d8dfe6176fb2f5f4aa2bbbc78e473, 3773651c746ff8e9dd041c921328221d7491c9d9, 3c7daf69c4dea1a415572c0459c052dc786d9a3f, b15fff4d1941f0ce2169ee24e4869eb487793252. a3d6f9794cc5919f19a3a432897d4581a158acbb.

**Validation:** local Backend and Desktop validation pending. This batch does not implement generic installation adapters for every discovered Runtime and does not close UMRMP managed install/activation/inference acceptance. See docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md.

---

## 2026-11-23 — Independent Runtime Storage focused validation correction

Developer-reported first focused run on the preceding source HEAD:
- Backend focused unittest command: **FAIL** — 52 tests, 25 errors and 3 failures.
- Main common cause for 25 installer errors: Runtime Manifest v2 installer compared the lexical parent path with its resolved parent, rejecting macOS temporary paths exposed through the `/var` alias.
- Other failures: packaged executable precedence over explicit executable was not preserved; the new legacy-pointer fallback regression fixture wrote literal backslash-n characters instead of line terminators; the application-state symlink error was normalized to the wrong public error code.
- Ruff on the listed eight Backend files: **FAIL**, 6 findings (UP037, BLE001, two I001, two SIM rules).

Corrective source commit: `58e6597a711f5ab947b53ce4a4a56425aa581c59`.
Changes: canonicalize existing root ancestors while retaining final-component symlink/type checks; restore bundled executable precedence with managed Runtime fallback; catch only the typed storage configuration error; preserve the specific application-state symlink error; correct the fallback fixture; and resolve all six reported Ruff findings.

**Revalidation is pending.** The original failing command and Ruff command must be rerun on the new HEAD. No PASS is claimed. macOS sandbox access to an external Runtime volume and actual signed Runtime installation remain separate acceptance gates.

## 2026-11-23 — Runtime root bootstrap and validation fixture follow-up

Follow-up source commits:
- `99299ae91dfd64c7f6cacad6ed2398769038d696` — packaged Runtime bootstrap retains the independently configured managed Runtime root as fallback while preserving bundled-executable precedence; Runtime-root environment overrides now fail closed instead of silently ignoring UI configuration.
- `51c7f3b1f83a9f3e4d32d7648f9dbf31de68bb3d` — isolates storage API test configuration from the developer's real per-user storage settings and covers the Runtime-root environment override.

These are source/test changes only. Developer-local Backend and Desktop validation remain pending. Packaged macOS access to an external Runtime volume still requires a real sandbox acceptance check; no permission grant is inferred from path configuration.

## 2026-11-23 — Independent Model and Runtime Storage roots (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed inference now resolves Application State, Model Storage and Runtime Storage as separate roots. Optional `model_root` and `runtime_root` values are persisted in the existing per-user storage configuration; absent values retain the previous `app_state_root/models` and `app_state_root/runtimes` defaults. Registry, replay, consent and transaction metadata remain under Application State Root. Runtime installation/recovery accepts a Runtime root independent of that state root.

Desktop now exposes Model Storage on its existing destination and Runtime Storage under System & Inference Engines. Path updates change configuration only; no existing data is moved or deleted. Debug and Release use the same configured Runtime root rather than a fixed packaged-launcher override.

Source commits: `a93ffe01d60da382c6e4bde6a5fabe9843f71ffc`, `31e5698c91d62a316606c8fe60edaf1b5a3ad109`, `7b4c8f5c9900f4c306f6766a716ed21791c000b9`.

**Validation:** pending developer-local Backend and Desktop commands recorded in `docs/history/VALIDATION_LOG.md`. macOS sandboxed external-volume access and real signed Runtime installation remain unverified; UMRMP Batch 13 remains OPEN.

## 2026-11-23 — Normalize imported package and loose-folder inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The separate `GET /models/local-packages` inventory now uses schema version 2. Verified imported package entries and discovered loose model folders expose stable discovery and inspection state without claiming format compatibility or inference readiness. Loose-folder traversal now enforces a maximum depth of 32, a 20,000-file bound and a 2 TiB aggregate-size bound; symlink directories are excluded and existing package marker/file digest-size/path checks remain in force. The API remains read-only and does not mutate user model files.

Regression coverage was added for a digest-verified imported package and an unverified loose folder. This source change is part of Batch 09; local Backend validation remains pending.
## 2026-11-23 — UMRMP Batches 09–13 source implementation update

UI Preview approval was explicitly provided by the developer. The source implementation slices for Batches 09–12 and the Batch 13 acceptance matrix are now committed on `main`. Developer-local validation has **not** yet been run against this revision.

Implemented source changes:
- Batch 09: the managed model inventory now uses a versioned schema envelope and normalizes identity, discovery and inspection status. Top-level Safetensors artifacts receive bounded header/config architecture inspection. ONNX artifacts are visible with an explicit `FORMAT_INSPECTOR_NOT_REGISTERED` outcome; verified package manifests preserve ONNX as unsupported rather than selecting it as a runnable primary artifact. Arbitrary files and symlinks are not promoted to model entries.
- Batch 10: signed-catalog candidates that satisfy model/host capability matching remain visible even when signed review metadata, dependency closure or probe policy is missing. Installability is a separate per-candidate fact with reason codes.
- Batch 11: the app-owned adapter registry exposes typed descriptors for the actual dispatch capabilities. The only registered managed inference vertical remains `llama.cpp-cli` / GGUF / `text_generation`; no new runtime adapter or artifact was fabricated.
- Batch 12: Desktop consumes the generic model inventory API contract, renders compatible-but-not-installable candidates, and gates Install per candidate on its own installability and adapter facts. Installed, Active and Ready are populated from exact lifecycle identity evidence rather than inferred from compatibility.
- Batch 13: a source-level acceptance matrix and real-host validation runbook were added. Existing opt-in real-model and lifecycle suites remain the evidence path for actual execution and managed installation.

Source commits:
- `8f46904387eb560b755cc816cee0511a3554059e` — generic Safetensors/ONNX inventory discovery.
- `bd65a053069a47ada90bcbf953fb84c84d8bc628` — retain compatible non-installable candidates.
- `6029363df7a19e2e333e336dd017dddd3f5ae763` — candidate-specific installability and Desktop status rendering.
- `8c6cc8a3b2e734d3e9e4df6fd8df2ac9a3d6a659` — typed adapter capability descriptors.
- `2dbf88dcdad254c49911710262539a4ed82d0f20` — generic Desktop inventory service and candidate workflow.
- `6051db67ff7cffdb5e8ec0f009eebfa318d9cc55`, `69f0514c911fb4a935e0a6da92df8cd073b53ec6`, `a19d7c7a5d5447a9dccde8dd65d2b1c2eaf15645` — inventory and compatibility regression tests.
- `04ea8bf80e300c39b464aa5baef95061b9366585`, `194c3582c3269337e0d488c4d4b2ad69aee01f70` — normalized inspection states and precise package blockers.
- `35cc2848c7106b302876454f04e80a9662e78248`, `779cba01fd9eba0706814cf9b8cbb56946598ce3` — acceptance matrix and exact managed lifecycle-state reporting.

Operational limitations remain explicit:
- `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`.
- The official llama.cpp source catalog is discovery-only and does not authorize installation.
- No signed immutable, host-targeted install candidate with verified dependency closure and probe policy is currently configured.
- Safetensors has metadata inspection but no managed inference adapter; ONNX has no registered graph inspector or adapter.
- The existing real-model smoke test exercises download and generation with a separately configured llama.cpp executable; it does not prove the managed signed install → activation → model-specific readiness chain.

**Validation:** pending developer-local execution. No tests, formatter, analyzer, real install, activation or model inference result is claimed for this implementation revision. Batch 13 remains open until the managed-runtime acceptance path is exercised with a real signed package on the target host.
 
---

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

## 2026-11-23 — Consolidate Runtime installation entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Updated `System & Inference Engines` to use **Discovery Runtime** as the single primary installation path. The top card now only selects model/task context; duplicate compatibility and candidate-review controls were removed. The separate **External Runtime Review & Consent** heading/button was removed; exact signed candidate approval appears only after Install returns candidates. Installed-runtime activation/rollback and bundled-engine inventory remain separate lifecycle/status information. No Backend trust or lifecycle semantics changed. Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`. Focused local validation and manual visual review are pending; UI approval and Batches 09–13 remain blocked. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

---

## 2026-11-23 — Discovery Runtime test fixture correction (LOCAL RERUN PENDING)

Second developer-local run: Dart formatting was applied to all four targeted files and the formatter check then reported 0 changes. The three Discovery Runtime widget tests still failed with a 40 px root-column overflow because their test harness constrained the widget to a finite Scaffold body height, unlike the production page's SingleChildScrollView. Test commit `b601bf4cf222972f05e75f69b25205139a60db14` updates the fixture to match production scrolling. Targeted analyzer: 0 errors, 0 warnings, 14 info-level lints (including style infos and one deprecated DropdownButtonFormField.value). Focused tests must be rerun before UI review; Batches 09–13 remain blocked. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-23 — Discovery Runtime preview overflow correction (FIX COMMITTED; LOCAL RERUN PENDING)

Developer-local focused Flutter tests exposed vertical RenderFlex overflow in three Discovery Runtime candidate-card widget tests (21 px and 7 px). The initial combined test command failed; 101 tests passed but three new widget tests failed. Targeted analyzer completed with 0 errors, 0 warnings and 4 info-level lints. Formatter dry-run reported four Dart files needing formatting; no files were rewritten by the `--output=none` command. Corrective source commit `e111068354c4cc1aed2681e6bcfae5bd7f883fe2` increases candidate-card grid extent to 260 logical pixels. Re-run formatting, focused tests and analyzer locally before visual review. UI approval and Batches 09–13 remain blocked. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-23 — Local AI Setup hardware/runtime page separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Local AI Setup navigation now separates **Hardware & Model Tuning** from **System & Inference Engines**. Hardware specifications and all hardware-tuning controls are confined to the Hardware page. Runtime status, model/runtime compatibility, trusted candidate review, installation progress, activation/rollback, and Bundled Inference Engines are grouped under System & Inference Engines. Model Storage, Discovery Models and Downloaded Models remain independent destinations. Runtime handoffs from model import/download now open System & Inference Engines. Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`. Developer-local formatting, focused Flutter tests, analyzer and manual navigation/UI verification are pending. This is a UI organization change only; it does not close UMRMP lifecycle or inference acceptance gaps. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — UMRMP Runtime Management UI focused Flutter validation (PARTIAL PASS)

Developer-reported validation from `desktop/`: the focused native inference service suite passed (**89 tests**); targeted Flutter analysis completed with 14 info-level lints and no reported errors/fatal infos. Dart formatter changed `lib/screens/native_inference_screen.dart`; clean formatter rerun and local formatting diff commit status remain unverified. This is not full Desktop or UMRMP end-to-end acceptance. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`. Batch 06 remains OPEN; Batch 07/08 remain open.

---

## 2026-11-22 — UMRMP Runtime Management UI handoff (SOURCE COMMITTED; VALIDATION PENDING)

Local AI Setup now exposes a dedicated Runtime Management destination. Verified GGUF artifact/package downloads and local model imports navigate there with contextual guidance; MLX image packages identify the MLX-Gen 0.38.0 prerequisite and disclose its incomplete UMRMP lifecycle integration. The page reuses existing UMRMP consent/activation controls and preserves fail-closed trust behavior. This is a UI discoverability and handoff improvement only: automatic model-specific compatibility resolution, signed v2 installability, release trust/replay provisioning, persistent Batch 07 operation recovery and Batch 08 inference wiring remain open. Desktop validation is pending; see `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`. Runtime inventory and the source-grounded lifecycle/UI gap matrix are documented in [UMRMP Runtime Integration Audit](docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md).

---

The Debug acceptance script bootstraps the Backend package import path for direct path-based invocation. The validated-config snapshot correction has developer-reported local validation PASS: 35 focused tests passed (0.76s), compileall completed without reported errors, Ruff passed and `git diff --check` was clean. Source/test commits `0a818003c260dd5e22c1ca5f56037bd860d72716` and `394666a27a201e426e0da9c5086ef78c01aaca2e`. Real signed-artifact lifecycle acceptance remains pending. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 06 Debug acceptance scope (ADR-106)

Batch 06 remains OPEN and will be accepted against the real developer Debug Backend, not a built Desktop Release bundle. The UMRMP contract is unchanged: Health Check, Capability Probe, Atomic Activation, Active Runtime Pointer, Rollback and Runtime Recovery. Required evidence: isolated Development Trust Domain; signed manifest, immutable real Runtime artifacts and signed probe policies; explicit sequence-zero replay checkpoint; real installed dependency-closure activation and exact rollback; fresh Backend process recovery; developer-local validation. Debug does not bypass signature, replay, hash, path, probe-policy or process-supervision checks. See [Native Inference Runtime Checklist](docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md) and ADR-106.

A separate Debug harness is committed at `backend/scripts/runtime_batch06_debug_acceptance.py` with focused tests. It provisions only an explicitly confirmed sequence-zero checkpoint and uses the existing signed-catalog, activation and probe implementation; fresh-process verification enters the actual Backend lifespan. Local validation and real signed artifact execution are pending. Commands and constraints are documented in the [Native Inference Runtime Checklist](docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md).

Production macOS hard memory isolation remains unsupported under ADR-104 and blocks Production security/release readiness, not Debug lifecycle acceptance. Windows-native Job Object acceptance remains a separate deferred platform task. ADR-066 inference readiness is separate from Batch 06; model/runtime integration and Text/Image/Video E2E remain Batch 08.

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance compileall re-validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- After the three Ruff-driven corrections recorded immediately below, the developer reran the targeted compile check from `backend/`:
  ```sh
  .venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
  ```
- The command completed and returned to the shell prompt with no output or reported error. Record as **compileall PASS** for the nine listed source/test paths on the developer's macOS environment.
- Combined focused evidence remains: **31 passed, 5 skipped, 4 subtests passed** across the two pytest runs; targeted Ruff PASS; `git diff --check` completed without reported errors; this post-correction compileall PASS.
- This does not convert the five skipped tests into Windows-native evidence and does not establish production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance focused validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- Corrected the Ruff import-order issue in `backend/scripts/runtime_batch06_acceptance.py`, replaced explicit stdout/stderr PIPE capture with `capture_output=True` in the codesign preflight subprocess call while retaining `stdin=DEVNULL`, timeout and error handling, and removed an unused local binding in the acceptance regression.
- Code commits on `main`: `f4991e082f2daf74155640a2f096cae7c09638ae`, `387ec12603aeecdcc9cfbd9ea861a4a809600634`, `860af8592c6e798ca1a5a8b3030d8a89777377c3`.
- Developer-reported local commands from `backend/`:
  - `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py` — **17 passed in 0.17s**.
  - `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **14 passed, 5 skipped, 4 subtests passed in 2.14s**.
  - Targeted `.venv/bin/ruff check ...` over the nine affected source/test paths — **All checks passed!**
  - `git diff --check` — completed with no reported errors.
- Aggregate evidence: **31 passed, 5 skipped, 4 subtests passed** across the two pytest commands; Ruff and diff checks passed. The five skipped tests are not Windows-native acceptance evidence.
- This is focused local validation only. It does not establish Windows-native Job Object behavior, production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**
- `compileall` was not rerun after these three Ruff corrections; do not infer a post-correction compileall result from the earlier run.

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

## 2026-11-22 — Batch 06 Runtime Probe runner timeout validation (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

`RuntimeProbeRunner.run()` now rejects NaN/infinity and timeout values whose float conversion raises overflow/value errors, including extremely large integers. The normalized finite timeout is used consistently for platform dispatch and process/CPU timeout calculations.

Developer-reported local validation from `backend/`: **14 passed, 5 skipped, 4 subtests passed in 2.99s** for `tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`; targeted `compileall` completed without reported errors; targeted Ruff returned **All checks passed!**. Five skipped tests do not establish Windows-native acceptance. Implementation commits: `a115ed678554d5f4db9c0b8931b23c2ac07152d6`, `a018774f9f0519ad1c7ebc1e78f807a282201a13`, `e30227d81d4df6fd299c9cd66b068f3a8ed15ae0`. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 signed Probe argument policy validation (PARTIAL PASS; Ruff rerun pending)

Developer-reported callback tests passed (**18 passed, 11 subtests passed in 3.36s**) and targeted compileall completed without reported errors. Ruff found one test import-order issue, fixed in commit `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`; final Ruff confirmation is pending. This is focused macOS evidence only. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 signed probe argument validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`RuntimeProbePolicy` now enforces argument count, per-argument and aggregate UTF-8 byte limits, and rejects NUL/invalid UTF-8 at construction. This duplicates the runner's final pre-execution checks intentionally, so malformed signed policy cannot exist as a valid typed policy object. Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; regressions: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`. Local validation is pending; the previous 17-test callback run predates this change. See `docs/history/VALIDATION_LOG.md`. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe callback validation update (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

The developer reran `tests/test_runtime_probe_callbacks.py` from `backend/`: **17 passed, 6 subtests passed in 2.64s**. Targeted `compileall` completed without reported errors and targeted Ruff returned `All checks passed!`. This supersedes the previous 14-test callback-suite result. Scope is limited to the callback resolver suite on macOS; Windows-native acceptance, signed release trust/probe provisioning, packaged Runtime lifecycle and actual inference remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink rejection (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap:** Callback resolution previously checked whether the final package root was a symlink and then checked entrypoint components beneath it. Nested package_directory values are valid Registry paths, so this missed a symlink in an ancestor directory of the package root.

**Change:** The resolver now walks every component from the canonical Runtime Root through the package-directory and entrypoint paths and rejects any symlink. A regression covers a symlinked parent of a nested package directory.

**Source commit:** 006a2f42fbb403e43408824feb829b795eb42551.
**Regression commit:** 0457e632ee53a258b14cc15838ad353b6f543761.

**Required local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_callbacks.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py
- .venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py

**Developer-reported focused macOS validation:** 14 passed, 2 subtests passed; targeted compileall and Ruff passed. Static symlink-component checks do not eliminate concurrent path-replacement races or general external-writer interference. Windows-native acceptance, signed release policy/trust inputs, packaged Runtime lifecycle and real inference remain open. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported focused macOS validation: PASS** — **37 passed, 2 subtests passed in 3.04s**; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence boundary are recorded in `docs/history/VALIDATION_LOG.md`. This does not establish concurrent path-replacement race resistance, general external-writer protection, signed release bootstrap, Windows-native acceptance, packaged Runtime acceptance or real inference. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX Runtime Probe descendant cleanup (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- POSIX process-group supervision now kills descendants immediately after the primary probe exits, including when a child retains inherited stdout/stderr handles; the successful primary exit is no longer held open until timeout.
- Added regression `test_primary_exit_terminates_descendants_holding_pipe_handles`.
- Source commit: `ec4f61d64e76df7577bba3df64711f06b01109e1`; test commit: `7280ef1418a60d8f41ca56380016c670c60af37f`.
- Windows Job Object process-tree supervision already exists in source; Windows-native acceptance remains pending. No aggregate process-tree quotas or OS sandbox are claimed.
- Developer-reported macOS validation: **13 passed, 5 skipped in 4.02s**; targeted compileall and Ruff passed. The five skips are not Windows-native acceptance evidence. Batch 06 remains open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 Registry/Activation focused validation recorded

- Developer-reported macOS validation against main commit `fe0adbfbde0a332de45b2ba957f46013136c2306`: combined Registry/Activation pytest **45 passed, 11 subtests passed in 0.35s**; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`.
- The corrected rollback fsync-count regression is now locally validated in this focused scope. This is not full Backend validation or Batch 06 acceptance. Windows-native tests, actual signed Runtime probe policy and binaries, release-owned trust/replay provisioning, packaged lifecycle and real inference gates remain open.

---

## 2026-11-22 — Batch 06 activation rollback fsync regression correction (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

- Updated test_pointer_directory_fsync_failure_restores_previous_activation: the correct expected runtime-directory fsync count is three (backup, failed new pointer, restored previous pointer). Registry reconciliation is already synchronized to the previous activation and deliberately skips a redundant Registry write.
- Developer-reported pre-fix run: 44 passed, 1 failed, 11 subtests; compileall completed and Ruff passed. Post-fix developer-reported rerun passed: 45 tests, 11 subtests; targeted compileall and Ruff passed. Details: docs/history/VALIDATION_LOG.md.
- No production behavior changed. Batch 06 remains open.

## 2026-11-22 — Batch 06 Registry test syntax correction (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION RECORDED)

- Fixed backend/tests/test_runtime_registry.py test fixture at line 201: literal \\n sequences were replaced with actual newlines after developer-reported SyntaxError during collection.
- Production code is unchanged. Developer-reported combined Registry/Activation validation subsequently passed: 45 tests, 11 subtests, targeted compileall and Ruff. The exact evidence is recorded in docs/history/VALIDATION_LOG.md.
- Batch 06 remains open; no new acceptance gate is claimed closed.

## 2026-11-22 — UMRMP Batch 06: atomic activation-closure Registry synchronization (SOURCE COMMITTED; VALIDATION PENDING)

- Implemented one-publication Registry synchronization for an exact installed Runtime dependency closure; activation and recovery no longer update active flags through a sequence of per-record writes.
- The API validates immutable installed-record metadata, rejects missing/drifted/duplicate identities, supports scoped activation/deactivation and full deactivation, and skips a disk write when state is already synchronized.
- Added Registry tests for one-write dependency closure publication, missing/drifted record rejection, one-write full deactivation, and an activation integration regression.
- Source commits: `384437456e0457f5484d5f3263c43438b2117f51`, `0ea6700b326e18af7d1ec0f22dd932ad7cf7bcbd`, `446daa7906a0095b73239ec7a0018d9ddaefe942`, `663215e9fa53fa4ca9c0be4c91383823eadc9c96`, `fcd43fb76a1fb6afaf19e25393628362fab750e5`; test commits: `e88bd211de17d49f5fad5c6ca879a2deeb8bb4a3`, `78eeeda56e2d3a14ca8e711c7b1185a2424e4d9d`, `0d3631c9478429d30fa563d9e5a0bb93a7648ca2`, `e792853d18a09cb016173d856ab3f64d438a1927`. Exact required local commands and full commit record: `docs/history/VALIDATION_LOG.md`. Developer-local pytest, compileall and Ruff validation are **PENDING**.
- Pointer and Registry remain separate durable files. Release Bootstrap, concrete signed trust/replay/probe inputs, actual Runtime binaries, Windows-native acceptance, and real inference remain open. Batch 06 is not complete.

## 2026-11-22 — UMRMP Batch 06 activation crash/restart tests: focused local validation PASS

- Developer ran the focused validation locally on macOS from `backend/`:
  - `.venv/bin/pytest -q tests/test_runtime_activation.py` — **22 passed in 0.30s**.
  - `.venv/bin/python -m compileall -q tests/test_runtime_activation.py` — completed successfully.
  - `.venv/bin/ruff check tests/test_runtime_activation.py` — **All checks passed!**.
- This supersedes the PENDING status for these two process-crash/restart regressions only.
- Scope remains limited to `tests/test_runtime_activation.py`; no claim is made for the full Backend suite, real Runtime binaries, power-loss durability, packaged Release Bootstrap, Windows-native acceptance, or model inference.
- Batch 06 remains open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — UMRMP Batch 06: activation recovery across process restart (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added child-process regressions at two transaction boundaries: process exit after backup publication but before pointer replacement, and process exit after pointer publication but before Registry synchronization.
- A fresh manager in the parent process runs recovery and verifies retention of the correct activation plus Registry reconciliation.
- Tests: `test_process_crash_after_backup_commit_keeps_previous_activation` and `test_process_crash_after_pointer_commit_is_recovered_after_restart` in `backend/tests/test_runtime_activation.py`.
- Required local validation from `backend/`: `.venv/bin/pytest -q tests/test_runtime_activation.py`; `.venv/bin/python -m compileall -q tests/test_runtime_activation.py`; `.venv/bin/ruff check tests/test_runtime_activation.py`. Status is **PENDING**; the assistant did not run these commands.
- This covers one process-crash boundary only. Power-loss guarantees, packaged Release Bootstrap, actual release trust/replay/probe inputs, Windows-native acceptance and real inference remain separate open gates. Batch 06 is not complete.

## 2026-11-22 — UMRMP Batch 06: POSIX package-tree durability (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Installer re-walks the extracted staging tree without following links, fsyncs regular files and directories bottom-up on POSIX, then fsyncs both sides of the staging-to-final rename before registry publication.
- Post-rename directory-fsync failure preserves the final package and ownership marker for next explicit-install reconciliation.
- Source: `7d559b985166fe12a65114da5237715f16f7019c`; regression tests: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`; ADR-103; contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
- Developer-reported local macOS validation: **62 tests + 11 subtests passed** across installer, registry and activation; targeted compileall, Ruff and `git diff --check` passed. The assistant did not execute these commands; exact evidence is in `docs/history/VALIDATION_LOG.md`.
- Windows package-tree durability, universal power-loss acceptance, release-owned production trust/probe inputs and full Batch 06 acceptance remain open.

---

## 2026-11-22 — UMRMP Batch 06: durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS — macOS)

- POSIX registry replacement now includes parent-directory fsync. If the post-replace sync fails, the registry attempts exact previous-state restoration and reports a stable recovery error if that cannot be confirmed.
- Installer retains renamed package directories and ownership markers after ambiguous registry recovery so the next explicit install can reconcile safely.
- Source: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`, `ab29cc14791c073617476d9deff8ee6ff9a9652b`; regressions: `919a71760242460eaadb9f94d53fb36560fc82cd`, `a9369f33c17711d78a31d063e9583168a95d6c66`.
- Developer-reported focused macOS validation: the newer combined installer/registry/activation run passed **62 tests + 11 subtests**, targeted compileall, Ruff (`All checks passed!`) and `git diff --check`; this supersedes the earlier 59-test result. Activation regression correction: `eb8a41a149b38982ec06f2718058fcc3f6c57bc2`.
- This does not establish full filesystem power-loss durability, Windows behavior or Batch 06 acceptance.

---

## 2026-11-22 — UMRMP Batch 06: Darwin Runtime Probe resource-limit correction (FOCUSED LOCAL VALIDATION PASS — macOS)

- Developer-reported macOS focused re-validation passed: pytest **12 passed, 5 skipped in 2.56s**, targeted compileall completed without reported errors, and targeted Ruff returned **`All checks passed!`**.
- Darwin applies the per-process CPU limit but does not attempt RLIMIT_AS; non-Darwin POSIX retains the address-space limit. Lower inherited limits are preserved. The five skipped tests are not PASS evidence; Windows-native Job Object integration still requires a Windows host.
- **macOS has no hard per-process memory cap in this slice.** CPU, wall-clock, output, concurrency and process-group controls remain; native macOS memory isolation requires a separate design.
- Source commit: 46fa1a2c3b0655af06de68779993eafcd4b6b2f0; tests: 42a1f2e6afd03d3bc28a4df2474938a86472a877 and ea1c7b25b8129a122d36a3f964abbb228e36919d.
- Exact commands and evidence are in docs/history/VALIDATION_LOG.md. Batch 06 remains open.

---

## 2026-11-22 — UMRMP Batch 06: per-process Runtime Probe CPU and platform-qualified memory ceilings (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Added per-process CPU-time and memory ceilings to the existing bounded Runtime Probe runner. The CPU budget is min(30 seconds, ceil(signed probe timeout)); memory is 512 MiB per process.
- POSIX uses a trusted standard-library bootstrap to set RLIMIT_CPU and RLIMIT_AS before execve of the validated entrypoint; it respects lower inherited hard limits and avoids preexec_fn.
- Windows configures Job Object per-process CPU-time and committed-memory limits before resuming the suspended child.
- Added POSIX inherited-limit and Windows limit-configuration/dispatch regressions. POSIX virtual address-space and Windows committed-memory are distinct native metrics. These are per-process ceilings, not aggregate process-tree quotas or an OS sandbox.
- Source commits: 47a897effedd4b8f2f3b70f1072181b775e54710, 8ba81aa771edaeb5a1c903d43ec202650e7cc76b; tests: 6b509995187612f5cf44c4ffe22fd8e672af731d, 941daaa8485f74ffcd9b7da1d5326f0baf6d8284, e5908ca46f87b0635ad83a8e6f3a96d8cb8c2f2d.
- Developer-reported corrected macOS validation: **12 passed, 5 skipped** across the POSIX runner and cross-platform dispatch suites; targeted compileall and Ruff passed. The five skipped tests include Windows-native integration and do not establish Windows acceptance. Darwin has no hard per-process memory cap in this slice. Exact commands: docs/history/VALIDATION_LOG.md. Batch 06 remains open.

---

## 2026-11-22 — UMRMP Batch 06: signed probe-policy freshness enforcement (FOCUSED LOCAL VALIDATION PASS)

- Removed the indefinite converted-policy cache from TrustedRuntimeProbePolicyResolver. Every health/capability policy lookup now consults the provider; the provider remains the sole owner of the bounded cache for unexpired, sequence/digest-matching verified manifests.
- Added regressions for repeated lookup, provider rejection after a previous successful lookup, and re-evaluation of a missing policy.
- Source commit: 876087e30380ca6931ba956e1fb234b034d4bfa4; tests: 5f2ac10da99aa6577924ecbb24a2beb7fa24ea3e. Developer-reported local macOS validation: **31 passed, 2 subtests passed in 2.73s**, targeted compileall clean, Ruff `All checks passed!`; exact commands: docs/history/VALIDATION_LOG.md.
- This is a freshness-boundary correction only. Windows-native acceptance, OS resource isolation, packaged trust/replay, concrete release policy values and real inference routing remain open; Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: ambiguous active-pointer commit recovery (FOCUSED LOCAL VALIDATION PASS)

- Activation attempts to restore the previous active pointer and reconcile registry flags when pointer publication raises after a possible atomic replace; failed recovery clears active flags best-effort and raises `runtime_activation_commit_recovery_failed`.
- Initial local run: 46 tests + 4 subtests; compileall completed; Ruff reported three findings. Correction commit: `a60ad280b6f62c8a2033361d97f4069b767bc085`.
- Second local run against that correction: 46 tests + 4 subtests passed; compileall completed; Ruff reported one F841 unused exception binding. Source-only correction: `0ee94f2b152a935e28776f727cbe1bab5044a1d4`.
- Final developer-local validation against `0ee94f2b152a935e28776f727cbe1bab5044a1d4`: **46 passed, 4 subtests passed in 0.67s**; targeted compileall completed without reported errors; Ruff **`All checks passed!`**. Exact commands and scope: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused activation/controller/composition/API automated suite and targeted compile/lint on local macOS only. General power-loss durability, external writers, Windows-native acceptance, packaged acceptance and full Batch 06 remain open.

---
## 2026-11-21 — UMRMP Batch 06: durable active-pointer deactivation (FOCUSED LOCAL VALIDATION PASS)

- `RuntimeActivationManager` now fsyncs the runtime directory after deleting an existing active pointer during deactivation/recovery; atomic pointer writes use the same directory-fsync helper.
- POSIX regressions cover successful fsync and fail-closed behavior on fsync failure. Contract and history are synchronized.
- Source commit: `afe73b627ea43f05c3abd6a55c625b6beb8a52e1`; tests: `c37d1ce26a2611c08c8c41aa8ca6edb9bac2d1ec`; contract: `22fb90ab783a81a33af708dec79e0393ba456447`.
- Developer-reported local validation: **45 passed, 4 subtests passed in 0.81s**; targeted compileall completed without reported errors; targeted Ruff returned **`All checks passed!`**. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This PASS covers activation/controller/composition/API regression suites and targeted activation source/test compile and lint on local macOS only. Whole-filesystem power-loss guarantees, arbitrary external writers, Windows-native validation, packaged acceptance and full Batch 06 remain open.
- This improves the durability of pointer removal only; whole-filesystem power-loss guarantees, external writers, Windows-native validation, packaged acceptance and full Batch 06 remain open.

---
## 2026-11-21 — UMRMP Batch 06: preclaimed runtime staging ownership recovery (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

- Installer now writes and fsyncs an exclusive ownership sidecar before creating each cryptographically unique private staging directory. Explicit-install recovery is capped at 8,192 direct children, checks exact marker size before reading, and handles both marked abandoned directories and marker-only claims left by interruption before directory creation.
- Unknown/unmarked entries, malformed markers, symlinks and unrelated data remain preserved. Added simulated process-crash and ordinary mkdir-failure regressions.
- Source commits: `edace0563a3da18e56b4e6fb27e9b8b30bc4400e`, bounded recovery hardening `a27d396534195e2295f787fa6e59886c8bd3d763`; test commits: `0e46cb98439512c8e485aec98ff96ae139e71fdb`, `f390d3a756bf43a77c5bb13a44897405ee980cce`, `7009e054c658df30b247fb4cfacf01b0e9833c07`, fixture correction `5bf906a59b88b8e5740ab2338fec4e3b7a9fe156`, bounded enumeration regression `317683d7c5c3e1fe314a14e06e3accbfde4ac638`.
- Developer-reported local validation: focused pytest **96 passed, 15 subtests passed in 2.10s**; targeted compileall completed without errors; targeted Ruff returned **`All checks passed!`**. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused installer/registry/activation suite and the targeted installer source/test compile and lint scope only. Windows-native probe integration, packaged production acceptance, power-loss durability and arbitrary external writers remain open. Batch 06 is not complete.
- This closes the previous staging-directory/ownership-marker process-crash interval in source only. Power-loss durability, arbitrary external writers, managed inference routing, signed release policy/provisioning and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: installer publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- User-reported validation against the corrected installer recovery tests: **92 passed, 15 subtests passed in 1.90s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**.
- The final test-only Ruff correction combines two nested context-manager pairs in the publication crash regressions. Commit: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.
- Exact commands and scope: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused installer/registry/activation regression suites only. At the time of this earlier publication-reconciliation validation, the staging-directory/adjacent-marker creation window remained open; the newer preclaimed-staging slice above supersedes that gap and awaits local validation. Power-loss durability, external writers, managed inference routing and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: interrupted installer final-directory publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- Newly extracted package directories receive a private package-local marker containing the canonical inactive RuntimeRecord identity before staging-to-final rename.
- On the next explicit install, under the established install-lock then runtime-transaction-lock order, exact registry matches retain the directory and clear the marker; marked directories with no registry identity/path reference are removed as interrupted pre-publication orphans. Conflicting references fail closed; unknown/malformed markers, symlinks and unmarked entries are preserved. The recovery scan is capped at 8,192 direct-child entries and marker files at 4 KiB.
- Marker cleanup after atomic registry publication is best-effort and recoverable on a later explicit install. No startup sweep or active-state mutation is introduced.
- Added crash-window regressions for interruption after rename/before registry publication, interruption after registry publication, post-commit activation, and unknown-marker preservation.
- Source commits: c10198d48c301e5859dea2c8f433179b6d98318d, 58726743426e232716521397b3b66feeee13b41f, c49039b4cbebdccadd2bd7282ab89906d68dd02c, 0ad5660cb25e1f4f7739472e12687c62b830352b, 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6; test commits: 5a6304525a98508e4ffd3264cddc7878c6fc8de4, f50acf9fa2b38149598142df7c6c0f76d6f7a767, 2915cbdafe9febb12726231fd1b9236e032d117c, 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7. Developer-reported focused local validation for the installer/registry/activation suite passed: **92 pytest tests + 15 subtests**, targeted compileall and Ruff; see docs/history/VALIDATION_LOG.md. This is focused automated coverage, not packaged production acceptance or general power-loss acceptance.
- At the time of this earlier source commit, the staging-directory/adjacent-marker creation window remained open; the newer preclaimed-staging slice above supersedes that gap and has its own focused local validation PASS recorded in docs/history/VALIDATION_LOG.md. Power-loss durability, external writers, managed inference routing and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: ownership-marked abandoned staging recovery (FOCUSED LOCAL VALIDATION PASS)

- Runtime Manifest v2 installer marks newly created extraction staging directories with a private adjacent ownership sidecar.
- At the beginning of a subsequent explicit install, while holding the installer lifecycle lock, it removes only direct-child staging directories with the exact MYAGENT marker; unmarked directories, malformed/unknown markers, symlinks and unrelated entries are preserved.
- Normal cleanup removes owned staging markers. Regression tests cover stale marked staging removal and preservation of unknown/unmarked entries.
- Developer-reported post-correction local validation: **87 pytest tests + 15 subtests passed in 1.98s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!** Exact commands and scope: docs/history/VALIDATION_LOG.md.
- The marker-creation crash window and crash after final-directory rename but before registry publication remain open. No startup sweep or inference-routing change is introduced. Batch 06 and packaged production acceptance remain incomplete.
- Source commits: installer 8652401ac531a0c5f6967992aa4d40db90844505 / bc10b1fd45819d8b9e3628fd18fb9532726381b5; recovery enumeration hardening f32da05c2e84e732e094581efa9da6208046353a; tests 7c74bc5d4249708b3fd8a602f1d5e60744990f94 / d6b6f848e03ae4894fb70dc55ed9129de9a3cd84. Ruff correction: 1f4102f37750cf858d75792316cb522da23bf1f0.
---

## 2026-11-21 — UMRMP Batch 06: completed startup recovery prerequisite for lifecycle API (FOCUSED LOCAL VALIDATION PASS)

- Runtime activation status, activate and rollback API operations now require an injected controller and a successful startup recovery result (`active`, `rolled_back` or `deactivated`).
- Missing, `not_configured`, `not_run`, `failed` or unknown recovery state fails closed with HTTP 503; controller injection alone is insufficient.
- Backend initializes recovery state explicitly and API regression tests cover all three lifecycle operations.
- Rollback and rollback-availability reject boolean backup schema versions; recovery, rollback and controller-status regressions cover this strict schema boundary.
- Developer-reported local validation PASS (2026-11-21): **49 pytest tests + 7 subtests**, targeted compileall completed without errors and Ruff returned `All checks passed!`. This validates the five focused Backend suites only; it is not full Batch 06 or packaged production acceptance.
- Details: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 06: Windows runtime probe process supervision (MACOS FOCUSED VALIDATION PASS; WINDOWS-NATIVE ACCEPTANCE DEFERRED)

- Added a Windows-native Job Object process supervisor and routed the existing RuntimeProbeRunner through it on Windows; the POSIX process-group path remains unchanged. Preserve this source and its tests.
- Windows creates probes suspended, assigns them to a kill-on-close Job Object before resume, restricts inherited handles to explicit standard streams, enforces bounded stdout/stderr reader threads and terminates descendants when the primary process exits.
- Added cross-platform dispatch coverage and Windows-only integration tests for success, timeout, output overflow and descendant cleanup.
- Developer-reported macOS validation: Ruff **All checks passed!**; focused pytest **10 passed, 4 skipped**; targeted compileall completed without errors. The four skipped tests are Windows-native integration tests and remain unexecuted without a Windows host.
- This does not establish Windows-native acceptance, an OS sandbox, CPU/memory quotas, packaged production acceptance or full Batch 06 completion. Windows compatibility is deferred until the complete macOS product scope is implemented and accepted; only then will a fresh repository/architecture audit define a dedicated numbered Windows phase. See docs/roadmap/ROADMAP.md.
- ADR-098 and the UMRMP contract are updated. Exact source commits and validation evidence: docs/history/VALIDATION_LOG.md.
---

## 2026-11-21 — UMRMP Batch 06: managed runtime startup recovery gate (FOCUSED LOCAL VALIDATION PASS)

- Extracted startup activation recovery orchestration into `backend/agent/inference/runtime_activation_startup.py`; synchronous recovery executes via a worker thread.
- Accepts only `active`, `rolled_back` and `deactivated`. Missing recovery method, exception or unexpected result records a fail-closed error for runtime lifecycle API operations.
- Startup without explicit release controller is recorded as `not_configured`; no runtime readiness is implied.
- Added startup lifecycle tests and API regression. User-reported local validation after the B023 fix: targeted Ruff `All checks passed!`; focused pytest `44 passed, 3 subtests passed in 0.74s`. Targeted compileall was not rerun in this follow-up. This is a focused validation slice only; see `docs/history/VALIDATION_LOG.md`.
- Source commits: `e522c1541489e50df2fcba04b77cb47eea17f239`, `ca1e8152e2c2cc21b65366d171e4351feb5345c5`, `534c47fde577d5186cf1ca4e1b410ff23f90cbac`, `246685c807de12e63dbfb78370e19fea6f50ba4b`, `f3c63ab35abdca515cf93b478c423542b55610a7`.

---

## 2026-11-21 — UMRMP Batch 06: fail-closed runtime recovery snapshot handling (FOCUSED LOCAL VALIDATION PASS)

- Recovery now accepts the previous pointer only when the backup has the exact schema-v1 envelope, points to the exact installed closure and passes health/capability probes.
- Corrupt or untrusted backup state results in deactivation instead of aborting before registry reconciliation. If pointer replacement/removal fails, registry active flags are cleared before the error is propagated.
- Added regressions for corrupt backup JSON, unsupported schema, unhealthy previous runtime and symlinked active pointer.
- Source commits: recovery `5bd5acc6fc9d75e5d34787587124d0b13bc18942`, `11f43d7bf498aa7effd97d5aa55b248ca6934af9`; tests `5547b5b2cc7d1c5ebe60309381cc0654319cf31a`, `d2d13a6eacf8f49e7f8ec77b51ea7f707dcd32d7`.
- User-reported focused local validation passed (2026-11-21): 37 pytest tests passed in 0.74s across activation/controller/composition/API; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Full Batch 06 remains incomplete.

---

## 2026-11-21 — UMRMP Batch 06: signed-manifest runtime probe policy integration (FOCUSED LOCAL VALIDATION PASS)

- Runtime Manifest v2 packages may carry an optional signed `probe_policy` defining bounded health/capability argv, timeout and allowlisted environment.
- Candidate fingerprints bind the policy when present while preserving legacy fingerprint canonicalization when the optional field is absent.
- The consent provider resolves policy only for exact installed artifact identity in a trust-verified dependency closure. The callback policy resolver re-queries the provider on every resolution; only the provider may reuse its bounded, unexpired verified-manifest cache with matching sequence/digest.
- Activation composition and the Backend release hook now construct probe callbacks from this signed policy path. Desktop/HTTP cannot supply probe arguments or environment; missing policy fails closed.
- Contract, fingerprint, provider, resolver and composition regression tests were added. User-reported local validation: pytest **104 passed, 38 subtests passed in 5.46s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** after correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`. The fixture timeout was increased to 10 seconds before the successful pytest rerun; see `docs/history/VALIDATION_LOG.md`.
- ADR-100 and `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md` define the boundary. Actual signed release policy values, Windows process-tree supervision, OS sandbox/resource quotas, packaged trust/replay and real inference routing remain open. Batch 06 and production acceptance are not complete.

---

## 2026-11-21 — UMRMP Batch 06: bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

- Added `backend/agent/inference/runtime_probe_runner.py` and focused tests. The POSIX-only runner uses shell-free argument vectors, package-root executable containment, explicit allowlisted environment, a 30-second timeout ceiling, 64 KiB per-stream output caps enforced while streaming, and a two-process concurrency ceiling. Timeout/output overflow terminates the process group.
- It is an execution primitive only: no llama.cpp command arguments or capability mapping are invented; no default activation callback is wired. Windows process supervision, OS sandboxing, CPU/memory quotas, production release policy, packaged activation and inference routing remain open.
- Developer-reported local validation passed on 2026-11-21: focused pytest 9 passed in 1.75s, targeted compileall completed without errors, and targeted Ruff returned All checks passed!. Exact commands: `docs/history/VALIDATION_LOG.md`. See ADR-098.

---

## 2026-11-21 — UMRMP Batch 06: installer and activation publication lock domains (FOCUSED LOCAL VALIDATION PASS)

- Final developer-reported local validation: **73 tests passed, 11 subtests passed in 1.86s**, targeted compileall completed without errors, and targeted Ruff returned All checks passed!.
- Final test-only import-spacing correction: 46d598eccc07e65c35dce16acd2ed59613e72dca; full commands/evidence are recorded in docs/history/VALIDATION_LOG.md.
- The installer lock serializes cooperating installer lifecycles; the shared runtime transaction lock is acquired only for final package publication and registry commit. External writers and interrupted-install crash recovery remain outside the guarantee.
- This is focused validation only, not Batch 06 or production acceptance. Concrete probes, packaged activation and actual inference routing remain open.

---

## 2026-11-21 — UMRMP Batch 06: installer and activation publication lock domains (FOCUSED LOCAL VALIDATION PASS)

- Added `.managed-runtime-install.lock` to serialize cooperating installer lifecycles across shared resumable downloads and staging.
- Installer final version-directory publication, registry reconciliation/publication and failure cleanup additionally use `.managed-runtime.lock`, shared with activation/rollback/recovery and registry mutation. Network download/extraction do not hold the activation transaction lock.
- Lock ordering is installer lock then runtime transaction lock. Recursive same-thread install attempts are rejected, and progress/checkpoint callbacks stay outside the transaction lock. Both locks are advisory; arbitrary external writers remain outside the guarantee. Interrupted installer crash recovery remains open.
- Source commits: lock primitive `741346dd125ce65a4bbedf69a508fb72eb128f83`; installer `e2d525d60cb1508e49fb5ff4fac0de8518329bbd`, import fix `36ced89d32c77f84d209cdf04902f40682a12e2d`, lock error handling `46ff8744c614cc7f7240a52eaf2d971942d40f39`; lock tests `416cfa34d17d62fffd0fd6c4c2a668b4d537188f`; installer tests `24c3f516add81d6804954d12b9d50febbd1ed2fb`, import fix `37a223406892b554583ddc030d100c8e8f6d6fa3`.
- Final local validation passed: 73 tests, 11 subtests, targeted compileall and Ruff. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: cross-process activation transaction lock (FOCUSED LOCAL VALIDATION PASS)

- Managed-runtime registry mutations and activation/rollback/recovery transactions now coordinate through a shared advisory lock under the existing application state root. Controller status uses the same lock for a consistent snapshot.
- The lock is reentrant within a thread, serializes cooperating Backend processes, rejects symlinked/non-regular/multiply-linked lock files, and is not provisioned by read-only registry operations.
- Added a spawned-process exclusion regression and registry lock lifecycle assertions.
- Source commits: lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`; registry `93439eeef42a959e8448d780d5ff14c035175e34`; activation manager `7d6b4468c702adeafa4f32104e12183154b0596f`; controller `df8830070a2e83cd3bad349214dc933cb85f870a`; tests `1f3f62659edf203377caf44b399d5a37132a98d8`, `73be612604a73d4bacfd300a1fdde533706f616a`.
- Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** This does not provide concrete release-owned probes or change ADR-066 inference routing. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 06: bounded capability probe evidence (FOCUSED LOCAL VALIDATION PASS)

- Activation bounds capability evidence to the v2 manifest maximum of 64 identifiers and validates the manifest identifier grammar for probe output and signed required-capability inputs. Malformed, oversized, duplicate or non-string required IDs fail before active-pointer publication.
- User-reported local validation: **60 passed, 11 subtests passed**, targeted compileall completed without errors, targeted Ruff **All checks passed!**
- This is not a concrete platform probe and does not establish timeout/process isolation or llama.cpp invocation semantics.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- See `docs/history/VALIDATION_LOG.md`.


- Activation now bounds capability evidence to the v2 manifest maximum of 64 identifiers and validates the manifest identifier grammar for both probe output and signed required-capability inputs. Malformed, oversized or duplicate required IDs fail before active-pointer publication.
- This is not a concrete platform probe and does not establish timeout/process isolation or llama.cpp invocation semantics.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, malformed-input hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, non-string input regression `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- Local pytest, compileall and Ruff validation are pending. See `docs/history/VALIDATION_LOG.md`.


### Batch 06 — explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

- Added a release composition builder and `configure_release_runtime_activation()` hook in `backend/main.py`. It composes the current trusted-candidate provider, exact installed-closure resolver, transactional manager and controller over one shared registry.
- Composition validates the release configuration and opens only the existing replay checkpoint; it does not fetch a manifest or provision state. Release bootstrap must supply the exact host target and bounded non-shell health/capability callbacks before lifespan startup.
- Normal Backend startup remains controller-disabled. Late configuration and controller replacement are rejected. ADR-066 app-bundle inference isolation is unchanged.
- User-reported focused validation: **56 tests + 11 subtests passed in 0.79s**, targeted compileall completed without reported errors, and targeted Ruff returned **All checks passed!** Exact commands and source commits are recorded in `docs/history/VALIDATION_LOG.md`.

---

### Batch 06 — activation trusted-candidate lookup bridge (FOCUSED LOCAL VALIDATION PASS)

- `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` returns only an exact current candidate from the consent workflow's trust-verified signed catalog and existing replay checkpoint.
- Missing release configuration/checkpoint, invalid identity or absent/incomplete candidate fails closed. No replay provisioning or startup network access occurs.
- User-reported focused validation: 41 tests + 11 subtests passed; targeted compileall completed without errors; targeted Ruff returned `All checks passed!` after commit `94b71f6d467f47605714cba8261576949adb6946`.
- This validates the lookup bridge only; release composition/probes, packaged activation, inference routing and real model inference remain separate gates. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

### Batch 06 follow-up — routing-boundary test lint corrections (2026-11-21)

- Fixed Ruff RUF012 by declaring `RuntimeRegistry.SUPPORTED_PLATFORMS` as `ClassVar[set[str]]`.
- Fixed Ruff I001 import ordering in `test_runtime_bootstrap.py` and corrected the fixture to contain a valid newline-terminated managed active pointer and executable script, so the competing managed candidate is genuinely valid.
- User-reported post-fix validation: 8 bootstrap tests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!`. Commits: `163b44c2da68729684b0cc3d0fd254fa73859fda`, `499b6389e5b16c82b3ddf3ea389766da8f19485a`; evidence in `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 06: Managed activation and bundled inference routing boundary (FOCUSED LOCAL VALIDATION PASS)

- Added a regression test proving that a Desktop-launched macOS app resolves llama.cpp only from its signed app bundle even when a different explicit executable and managed active pointer are configured. This preserves ADR-066 and prevents managed activation from bypassing bundle verification.
- The unbundled development path retains managed-pointer resolution. Managed activation state is not itself inference-readiness evidence; actual bundled verification and model-backed generation remain required.
- Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`. Focused local pytest (8 passed), compileall and Ruff passed; see `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`.
## 2026-11-21 — UMRMP Batch 06: Activation Controller Concurrency Hardening (FOCUSED LOCAL VALIDATION PASS)

- Serialized activation-controller status, activation, rollback and recovery. Status obtains one transaction-consistent snapshot of inventory, active identity, rollback availability and recovery status.
- Added a threaded regression proving status waits for the activation-manager transaction lock.
- User-reported validation: **30 tests + 11 subtests passed**, targeted compileall completed without errors and targeted Ruff returned **All checks passed!**
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `13563d285c1a8a9ba65c71b885ecc1c574c29481`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- The controller remains unconfigured by default; trust/replay release configuration, reviewed probes, packaged acceptance and real model inference remain open.

- Serialized activation-controller status, activation, rollback and recovery. Status obtains one transaction-consistent snapshot of inventory, active identity, rollback availability and recovery status.
- Added a threaded regression proving status waits for the activation-manager transaction lock.
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused local pytest, compileall and Ruff validation are pending. The controller remains unconfigured by default; trust/replay release configuration, reviewed probes, packaged acceptance and real model inference remain open.

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (CORE AND API/DESKTOP INTEGRATION FOCUSED VALIDATION PASS)

- Added `RuntimeActivationManager` over ManagedRuntimeRegistry. It requires the full installed dependency closure and verifies package containment, executable entrypoints, health and required capabilities before activation. Atomic active-pointer publication, durable last-known-good snapshot, explicit rollback and recovery are implemented.
- Core local validation previously passed: pytest **35 passed, 11 subtests passed**, targeted compileall completed without errors, and targeted Ruff returned `All checks passed!`.
- Added authenticated activation status/activate/rollback API, conditional Startup Recovery hook, installed-runtime inventory, Desktop service calls and explicit confirmation controls. User-reported local validation passed: Backend 44 tests + 11 subtests, compileall and Ruff; Desktop 89 tests and scoped analyzer (39 info-level lints, no warnings/errors).
- Added `InstalledRuntimeClosureResolver` and `RuntimeActivationController` to bind a trusted exact candidate to the complete installed dependency closure using package digest, target, manifest identity, candidate fingerprint and entrypoint. Required capabilities come from signed package metadata. User-reported controller validation: 29 tests + 11 subtests, targeted compileall and targeted Ruff PASS (`All checks passed!`); the import-order correction is committed in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. Evidence: `docs/history/VALIDATION_LOG.md`.
- The controller remains unset by default pending release-owned trusted-candidate lookup and reviewed bounded non-shell health/capability probes. Packaged trust/replay provisioning, packaged platform validation and real inference smoke tests remain open.
- Contract: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; ADR-097; Validation Log.

---

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- Added resumable allowlisted HTTPS downloads with candidate-bound partial state, strict Range/Content-Range validation, exact byte-count and SHA-256 verification, and atomic artifact publication.
- Added secure bounded ZIP/TAR.GZ extraction, dependency-first installation, immutable version directories and one atomic inactive ManagedRuntimeRegistry publication for the complete dependency closure.
- Authenticated Approve revalidates signed manifest/replay/candidate state and consumes the exact one-time approval before installation; Decline/Defer do not download or install. Desktop handles strict installed-but-inactive results.
- User-reported local validation: Backend **52/52 tests PASS**, Ruff PASS and compileall PASS; Desktop focused tests **85/85 PASS**. `flutter analyze --no-fatal-infos` completed with **0 errors, 0 warnings and 96 info-level lints**. Dart formatter validation was not run.
- Focused local scope is validated. Packaged acquisition remains pending release-owned trust configuration and replay checkpoint provisioning. Activation, active-pointer mutation, executable health-check, model loading and inference enablement remain Batch 06 scope.
- Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; API: `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; ADR-096; Validation Log.

---

## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED; ANALYZER DEBT ACCEPTED)

- Added candidate-bound Approve/Decline/Defer workflow, authenticated review/decision API, signed-manifest/replay revalidation, bounded one-time approvals and explicit update confirmation.
- User-reported local validation: Backend **142/142 tests PASS**, compileall PASS, Ruff PASS; Desktop service tests **83/83 PASS**, formatter verification **0 changed files**, macOS Runner **10/10 PASS**.
- Scoped Flutter analyzer exited 1 with **2 unused-field warnings** and **49 info lints**; this known analyzer debt is accepted and documented, not reported as PASS.
- Consent remains approval-only. No download/install/activation/health-check/rollback is enabled. Packaged candidate review remains fail-closed until release trust configuration and the existing replay checkpoint are provisioned.
- Contract: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; decision: ADR-095; validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED)

- Added `TrustedRuntimeCatalogResolver` over trust-verified Runtime Manifest v2 objects. It performs exact target, app-version and capability matching; pins exact package versions; and resolves required dependencies in dependency-first order, validating each dependency's app-version and capability requirements.
- Candidate fingerprints bind signed manifest sequence/digest and package artifact, entrypoint, resource, dependency, capability, license and provenance metadata. Incomplete review metadata remains visible but not review-ready.
- The resolver is pure/read-only. No trust roots, replay provisioning, consent, API/Desktop wiring, download, install, activation, health-check or runtime execution is enabled.
- Contract: `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`; decision: ADR-094.
- User-reported local validation: **44/44 focused tests PASS**, compileall PASS and Ruff PASS. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility (VALIDATED)

- Added engine-neutral `ModelRuntimeInspector`, immutable `ModelCapabilityRequirements` / `CapabilityRequirement`, declarative `RuntimeCapabilityProfile`, and `RuntimeCompatibilityResolver`.
- Inspection reuses the approved-root/symlink guard and bounded GGUF metadata parser. The task is explicit input; model architecture is read from GGUF metadata. Safetensors and ONNX remain unsupported because bounded metadata inspection is not implemented for them.
- Compatibility requires exact OS, architecture, backend and ABI matching, plus model format, architecture, task and all required capability IDs. All compatible profiles are returned; no runtime is selected or activated.
- Unsupported/incomplete model states and structured profile rejection reasons are explicit. No runtime catalog, trust, install, API, Desktop, startup or inference wiring was added.
- Contract: `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`; decision: ADR-093.
- User-reported local validation: **20/20 focused tests PASS**, **46/46 adjacent regression tests PASS**, compileall PASS and Ruff PASS (`All checks passed!`). Batch 02 focused automated scope is **VALIDATED**. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — UMRMP Batch 01: Managed Runtime Registry & Data Model (SOURCE COMMITTED; LOCAL VALIDATION PASS)

- Added `RuntimeRecord` and a separate `ManagedRuntimeRegistry` for durable installed-runtime inventory. The existing inference-time `RuntimeRegistry` remains unchanged.
- Runtime identity binds runtime ID/version and OS/architecture/backend/ABI, with package SHA-256, signed manifest sequence/digest, candidate fingerprint and safe managed-root-relative package/entrypoint paths.
- Registry reads/construction do not provision storage; persistence is atomic/private and validates schema, identities, digests, paths, symlinks and the one-active-version-per-runtime/target invariant.
- No downloader, installer, startup wiring, active-pointer integration, model compatibility, API or Desktop flow is enabled.
- ADR-092 and contracts: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`, `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.
- User-reported local validation: **14/14 focused tests PASS**, compileall PASS, Ruff PASS (`All checks passed!`). Packaged-runtime and end-to-end acquisition acceptance remain out of scope. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Inline conversation message copy/edit (FOCUSED AUTOMATED VALIDATION PASS; MANUAL ACCEPTANCE PENDING)

- User and assistant text turns expose Copy; eligible user turns expose an inline Edit editor with Send/Cancel.
- Send atomically truncates the backend transcript from the selected user message onward, then submits the revised text through the existing route. Earlier context is retained; all later transcript turns are removed and the answer is regenerated.
- Message IDs are returned by append APIs and retained in Desktop state. Attachment-backed turns and suffixes linked to Computer Use operations/proposals are guarded. Independent assets/operation records are not deleted.
- Validation: Backend store tests 8/8, compileall and Ruff PASS; Desktop focused tests 74/74, formatter check PASS; analyzer has seven info-level lints only and no errors/warnings. Manual macOS interaction/reopen acceptance remains pending. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


- User and assistant text turns expose Copy; eligible user turns expose an inline Edit editor with Send/Cancel.
- Send atomically truncates the backend transcript from the selected user message onward, then submits the revised text through the existing route. Earlier context is retained; all later transcript turns are removed and the answer is regenerated.
- Message IDs are returned by append APIs and retained in Desktop state. Attachment-backed turns and suffixes linked to Computer Use operations/proposals are guarded. Independent assets/operation records are not deleted.
- Backend and Desktop focused tests, formatting, analyzer and macOS acceptance are pending. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Source-less edit handoff guard (VALIDATION PENDING)

- Structured edit handoff without an available source image now returns a source-image prompt rather than exposing the internal control envelope. Commit: 2e3a265dc1af89e5b8c0f0e4a73c676b99a4287d. Validation pending.

## 2026-11-20 — Image handoff prompt and regression fixture correction (VALIDATION PENDING)

- The strict image-task handoff instruction is now attached to the ordinary local Chat inference request; Computer Use prompt/session handling is unchanged.
- Corrected the test envelope fixtures to use actual newline separators. Commits: 2a6069f884edc8c8745b12a5eef4832df3dbb649 and 4262d83abf60b83a465407668cee569c0f7680ab. Focused Flutter validation remains pending.

## 2026-11-20 — Image-generation intent routing and bounded text-model handoff (FOCUSED AUTOMATED VALIDATION PASS)

- Direct Persian generation prompts using natural delivery wording (for example «یک تصویر ... به من بده») are now recognized before text dispatch.
- If first-pass intent classification misses, an eligible local text model can signal an image task through a strict internal envelope. Desktop validates task, schema and exact original prompt, then dispatches unchanged user text to the exact locally selected image model. The intermediate text answer is suppressed and the user turn is not duplicated.
- No automatic model selection/substitution, cloud fallback, fan-out or retry. Computer Use/text-file flows are excluded; editing requires a valid source image.
- Fresh isolated-worktree validation: formatter check **PASS** (0 changed files); policy tests **14/14 PASS**; related Chat model-router, Composer and Native Inference tests **98/98 PASS**; scoped analyzer **PASS** (`No issues found!`).
- Code and protocol commits are recorded in docs/history/CHANGELOG.md. Real local-model marker compliance and end-to-end image generation/edit handoff remain pending.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (FOCUSED AUTOMATED VALIDATION PASS)

- Fresh isolated-worktree formatter verification passed with **0 changed files**; conversation timeline Widget tests passed **22/22**.
- Scoped analyzer: no errors or warnings; three info-level interpolation style lints remain.
- The conversation-wide Persian RTL / English LTR behavior and its regression tests are now syntactically and automatically validated. Manual macOS visual acceptance remains pending. See `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — RTL/LTR source syntax repair (REVALIDATION PENDING)

- Corrected literal escaped newline sequences in the conversation direction declarations in `desktop/lib/widgets/conversation_timeline.dart`.
- Repair commit: `292808883c168438f541fd8bd25feefd3a704750`.
- Formatter, focused Widget tests and analyzer must be rerun from latest main before acceptance.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (SOURCE COMMITTED; VALIDATION PENDING)

- Chat direction is inferred from user-authored message script and applied consistently to all turns, text, user image attachments and generated images; the image-generation placeholder stays centered.
- Persian RTL and English LTR regression tests added. Formatter, focused tests and analyzer remain pending.

## 2026-11-20 — Particle animation formatting and focused tests (PASS)

- Both Dart files formatted; formatter verification reports **0 changed files**.
- Focused Widget suite passed **20/20** after formatting.
- Analyzer has no errors/warnings; three info-level style lints remain.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Particle animation focused validation (PARTIAL PASS)

- Fresh isolated worktree: focused Widget suite passed **20/20**; analyzer found no errors/warnings and three info-level style lints.
- Formatter check still reports two Dart files require formatting. Formatting and post-format revalidation remain pending.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Image particle alignment test correction (REVALIDATION PENDING)

- User validation exposed a one-logical-pixel mismatch in the test expectation for the final image's left alignment (actual offset 13, expected 12). Corrected the regression assertion; production layout was not changed.
- Test correction commit: `e5d7248ddbfe1a4790e5c2a4658d19b90dfbd45f`. Focused tests must be rerun; no PASS is claimed yet.

## 2026-11-20 — Particle animation compile repair (REVALIDATION PENDING)

- User validation caught an orphaned fragment from the previous glass-light painter and a missing `PointMode` import in the particle painter.
- Repaired source in commit `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`. Formatting, widget tests, analyzer and macOS visual acceptance must be rerun before claiming success.

## 2026-11-20 — Image-generation particle morph animation and alignment

- The image-generation loading state now follows the supplied HTML reference using a 2,000-particle Flutter painter. Particles morph through sphere, torus, wave sheet and trefoil forms with 3D rotation, perspective and blue/violet/cyan hues.
- Loading frame: horizontally centered. Completed image: standard left-aligned Chat transcript position. Both use a 1:1 frame capped at 380 logical pixels; Save-on-hover remains on the completed image.
- Source commits: `766fb705ae439980244738b070e8ddaf07385a8a`, `f036fd1793d01140260c1f696cb483e0e6c4ebb7`, `978685765bd4a769cebf3c48d96a5c7ea14cf553`, `d951cc61098c486d712cd14daf651ccbee92bd27`, `89a76391240d6636344feb4b11452a63e211c888`, `83079de7bcb8d406635fd28ab1384963aa54b00c`, `32886cf4238f791a69516b2165ce2631b526880c`, `d5599065d5ecf6b3eb789821e6eb910b66f02d80`; test commit: `d11845b5f281424deac844c6a580790a8d64db7b`.
- Flutter formatting, focused tests, analyzer, macOS rendering/performance and manual visual acceptance remain pending.

## 2026-11-20 — Lazy Chat conversation persistence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- App startup and New Chat now use an ephemeral in-memory draft; no empty conversation is created until the first valid user submission. Attachment selection alone does not persist History.
- Backend History excludes empty records without deleting legacy files. Desktop/Backend local validation and macOS lifecycle verification remain pending. See ADR-091, `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
- Desktop commits: `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, `640b866119aaae5e77fe445750087b7c9d466493`; Backend commit: `29b7a7aacda33922d618a6fc8fba049ba9eede54`; store test commit: `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`.

## 2026-11-20 — Attachment/prompt adjacency test correction (RERUN PENDING)

- Corrected the attachment placement Widget test to allow adjacent attachment and prompt layout bounds to touch; containment in the black prompt input surface remains explicitly tested.
- Formatter and scoped analyzer passed in the developer attempt; focused Flutter tests must be rerun after test correction commit `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Place selected attachments inside the prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Pending image previews and non-image filename chips now render inside the black prompt-input surface, directly above the prompt TextField. The prompt remains available and editable below the attachment; no attachment preview remains in the surrounding glass Composer frame.
- Regression assertions cover image and non-image placement and prompt continuity. Source commit: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test commit: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`.
- Local Flutter validation is pending. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX image RAM-gate removal focused Backend validation PASS

- Developer reran validation after correction commit `29a29a135d4ef1e687498adff051481f8981334d`: focused image-generation/API Backend tests **12/12 PASS**, targeted `compileall` completed without errors, and Ruff returned `All checks passed!`.
- Validation log commit: `c3a1456f01c3b4abf80e568b320b712167625312`; changelog commit: `4e0db9eabeaf49fc11732e3e18fb0f6b2b4bd4e0`.
- This is focused code validation only. Actual MLX-Gen runtime activation, FLUX generation/editing, memory-pressure/OOM behavior and asset lifecycle remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — MLX RAM-gate removal Ruff correction (SOURCE COMMITTED; RERUN PENDING)

- Developer-local focused Backend tests: 12/12 PASS; targeted compileall completed without reported errors. Ruff identified two unused profiler-result assignments in Generate/Edit after the RAM threshold was removed.
- Kept the profiler calls (preserving system-profile availability checks) and removed only the unused assignments. Correction commit: 29a29a135d4ef1e687498adff051481f8981334d.
- Focused tests, compileall and Ruff rerun after this correction are pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — MLX image-generation RAM admission threshold removed (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the fixed 8 GiB available-RAM rejection from MLX-Gen activation, generation and editing. Available RAM remains diagnostic telemetry, not a hard admission gate.
- Platform/Metal checks, pinned runtime/model integrity and capability verification, serialized generation, dimension bounds, timeout/cancellation and temporary cleanup remain enforced. Low-memory runtime allocation/OOM remains possible.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc; contract commit: 52141da4b9a2502536a7b60ff30e46ee5efc7e08. Backend local tests, compileall, Ruff and real device generation are pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-generation intent regression validation PASS (FOCUSED)

- Fixed the overly broad edit-intent pattern that interpreted `make a car picture` as an edit request. Noun-qualified generation prompts now resolve to `generate`, even if a prior user image exists in the conversation; explicit edits and contextual follow-up edits remain supported.
- Developer-local Desktop validation: policy tests **12/12 PASS**; combined four-target Flutter suite **110/110 PASS**; scoped analyzer **No issues found!**.
- Source commits: classifier `a42a3b7bc0559be463ef69027c9fe2d203fda125`; regression tests `dcc80397b6697b4ce191055f22e6bb4878c9b396`.
- This is focused routing validation only. Actual MLX-Gen/FLUX activation, real generation/editing, asset save/reload and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-edit intent and source-image continuity validation PASS (FOCUSED)

- Chat now classifies named-object color changes (such as `change color M to gold`) as image-edit intent and can reuse the latest valid user-provided image from the conversation when a follow-up prompt omits a new attachment.
- Developer-local Desktop validation: dedicated policy tests **11/11 PASS**; combined Chat policy/model routing/Provider panel/native inference suite **109/109 PASS**; scoped analyzer **No issues found!**.
- This is a focused routing/dispatch regression PASS only. Real MLX-Gen/FLUX activation, actual image edit execution, asset save/reload and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

---

## 2026-11-20 — Focused MLX-Gen Image Provider Desktop validation PASS

- Developer-local targeted Flutter tests: **98/98 PASS** across Chat model routing, Active Providers and NativeInferenceService.
- Seven targeted Dart files were formatted; the follow-up check-only formatter passed with **0 changed files**.
- Scoped Flutter analyzer completed with **0 errors and 38 info-level style lints**; no zero-issue analyzer claim is made.
- Focused Backend gates remain PASS (15 tests, compileall, Ruff). Real Apple Silicon MLX-Gen activation, Generate/Edit, Chat asset lifecycle and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

---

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

## 2026-11-20 — MLX image output-size lookup correction (SOURCE COMMITTED; VALIDATION PENDING)

- Corrected Generate/Edit output-size checks to use the shared MAX_IMAGE_BYTES constant from agent.inference.image_input; ChatAssetManager does not expose this constant as a class attribute.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a. Focused Backend tests, compileall, Ruff and a real generation retry remain pending.

## 2026-11-20 — MLX image output-size correction focused validation

- Developer-reported focused Backend validation after source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a: 35/35 tests passed; targeted compileall completed without reported errors; targeted Ruff returned All checks passed!.
- Live Backend launch then exited because MYAGENT_LOCAL_CLIENT_TOKEN was not configured in that terminal. Real generation, generated-asset retrieval/save and Edit remain pending; see docs/history/VALIDATION_LOG.md.

## Generated Chat image presentation — validation status (2026-11-20)

The generated-image Timeline change is committed on `main). Focused Desktop Widget tests pass 19/19; the three-file formatter check passes after formatting; scoped analyzer has zero errors/warnings and three non-blocking style infos. Validation was performed in an isolated worktree. macOS hover reveal and writing image bytes through the native Save As dialog to a chosen path remain pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal (2026-11-20)

The saved generated-image library button and its Composer picker dialog callback have been removed. Attachment input, image generation, generated-image Save As and Backend saved-asset storage remain unchanged. A focused regression assertion was added; local Flutter validation is pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal — validation (2026-11-20)

The saved generated-image picker was removed from the Composer and the focused regression test passes (12/12). The targeted formatter check passes after formatting, and `flutter analyze lib/main.dart` reports no issues. Validation ran in an isolated worktree; formatter-produced local changes remain uncommitted there. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — MLX-Gen subprocess failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Generate/Edit failures now emit the nonzero subprocess exit code and bounded stderr tail to the local Backend log; stable API error codes remain unchanged. Source commit: `c4a5984d531de81a63ee2696e711a79d91e398da`.
- The root cause of the reported second image-generation failure is not yet known. Focused local validation and one reproduced failure with Backend diagnostics are pending.

## Image-generation loading presentation

The Desktop conversation timeline now has a dedicated design target for active local image-generation requests: a square 1:1 placeholder (maximum 420 logical pixels wide) with an inset dark surface, rounded 18 px corners, subtle teal border/glow, rotating orbital rings, radial glow, technical grid, sweeping arc and shimmer. It displays the current generation stage. The completed assistant image must replace the placeholder in the same timeline item and same frame via a 420 ms fade transition. The final image is clipped inside the rounded frame and retains Save-on-hover. Text-only and non-image task loading retain the generic indicator. Implementation is committed; focused automated validation and manual macOS visual acceptance are pending.

### Image-generation loading frame correction

The initial Flutter test/analyzer run exposed a malformed interpolation string and missing active-request state plumbing in `AgentHome`. These are corrected in commits `545b46718ef16fe7596d4fbc5e2ceb6f9f727853` and `12968d4ba848f6082038108d314174c79ce484ad`. Re-run formatter, focused widget test and analyzer; do not mark validation PASS until real output is available.

### Image loading frame — state wiring correction

The latest user validation ran 20 focused timeline tests successfully, but Flutter analyzer found four scope errors because the two `AgentHome` timeline call sites referenced parent-only `_imageProgressLabel` and `activeRequestId`. Both call sites now use the explicit `AgentHome` fields `imageProgressLabel` and `activeImageGenerationRequestId` (commit `d0df4a063f6c070a94ba17cc7debdd76c3e1da8a`). Re-run formatter, focused tests and analyzer against latest main before claiming validation complete.

### Image generation loading frame — validation status

User validation on the fetched main worktree: `flutter test test/widgets/conversation_timeline_test.dart` passed 20/20; Dart formatting check passed with 0 changed files after formatting; Flutter analyzer reported no errors or warnings and three non-blocking info-level interpolation lints. Manual macOS visual acceptance of the animated placeholder and image replacement remains pending.

## 2026-11-20 — Image-generation loading visual refinement

- Desktop image-generation placeholder now uses a single softly blurred light moving randomly beneath a semi-transparent themed glass layer; the prior orbital/scanning/shimmer elements are removed. The 1:1 rounded frame and same-frame image replacement remain. Source/test commits: `cb034eb540405705961b76c3354c7fbc0b2550cc`, `2492930a8377191e325e46b2c5cb2a1c50dd17b9`. Local validation and manual visual acceptance pending.

## 2026-11-20 — Icon-only Chat message actions

Copy and Edit controls beneath Chat text are now compact icon-only buttons. Their Persian labels appear as tooltips on pointer hover; no persistent action text is rendered. Clipboard and inline-edit/regeneration semantics are unchanged. Source commit: `85c71ef8d4288339b889e68c60dcaf0b2c4c9677`; regression test commit: `d882c46b5b7d729708b3d1289822b538f76e0b3c`. Focused validation and macOS hover acceptance are pending; see `docs/history/VALIDATION_LOG.md`.

### Icon-only Chat message actions — focused validation update

The user-reported Timeline Widget suite passed 24/24. Scoped Flutter analysis reported no errors or warnings, with three non-blocking interpolation info lints. The formatter command reported two changed files, so a no-write formatter verification remains pending. Manual macOS hover-tooltip acceptance remains pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — UMRMP Batch 03 validation complete

- Trusted Runtime Catalog & Package Resolution focused local validation is PASS: 44/44 tests, targeted compileall exit 0, and targeted Ruff `All checks passed!` (user-reported).
- The resolver remains read-only; runtime acquisition, consent, installation, activation, health checks and execution remain outside this batch and fail-closed. Exact evidence and commands: `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED; LOCAL VALIDATION RECORDED)

- Added a lazy trusted v2 candidate provider, authenticated review/decision API, candidate-bound consent identity and private atomic decision journal.
- Review and approval are bound to signed manifest sequence/digest, complete candidate fingerprint, runtime ID/version and OS/architecture/backend/ABI target. Every decision re-fetches and verifies the manifest and re-resolves the candidate; drift or removal requires new review.
- Approve, Decline and Defer are explicit actions. Review sessions and decisions expire after 15 minutes; approvals are single-use. Active managed runtime replacement requires a separate confirmation dialog and explicit update approval, and the approval is bound to the exact previous installed version.
- Desktop Native Inference UI displays manifest/package digests, exact target, license, source, revision, provenance, dependencies and candidate fingerprint. No downloader/installer/activation is called.
- API routes: `POST /api/v1/native-inference/runtime-consent/review` and `POST /api/v1/native-inference/runtime-consent/decisions`; both require local Desktop authentication.
- The checked-in macOS runtime acquisition config remains `{}`; the Backend uses `MYAGENT_APP_VERSION` passed only from the signed Desktop bundle's `CFBundleShortVersionString` and replay state is not provisioned by this batch. The candidate provider therefore fails closed until release-owned trust configuration and the existing replay checkpoint are supplied. Native Inference remains OPEN / NOT ACCEPTED.
- ADR-095 and contract updates are recorded. Backend and Flutter local validation remain pending; see `docs/history/VALIDATION_LOG.md`.

### UMRMP Batch 06 — trusted candidate lookup bridge (focused validation pass)

`RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` now resolves only an exact current candidate from the trust-verified catalog shared with consent review. It requires release-owned acquisition configuration and the already-provisioned replay checkpoint; no provisioning or activation is performed. User-reported local validation: 41 passed, 11 subtests passed, targeted compileall completed without errors, and Ruff passed after commit `94b71f6d467f47605714cba8261576949adb6946`. This remains a focused implementation validation, not packaged production acceptance.


## 2026-11-21 — Windows runtime probe supervision: macOS validation result

- Focused macOS validation against source commit `0525dd1f7d82c4ef2fcb37af193172e691f1a0fa` passed: Ruff `All checks passed!`, pytest `10 passed, 4 skipped in 1.14s`, and targeted compileall completed without errors.
- This validates the POSIX runner and cross-platform dispatch tests on macOS. Four Windows-native integration tests were skipped and remain pending execution on a Windows host; do not infer Windows Job Object acceptance from this result.
- OS sandboxing and CPU/memory quotas are not implemented or claimed. Batch 06 and packaged production acceptance remain open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

### Batch 06 — latest focused validation evidence (2026-11-22)

The nested Runtime Probe package-directory symlink hardening is developer-reported focused PASS on macOS: 14 tests passed, 2 subtests passed, targeted compileall completed without reported errors, and targeted Ruff passed. The evidence is recorded in `docs/history/VALIDATION_LOG.md`; it does not establish Windows-native acceptance, production release trust/probe provisioning, packaged Runtime acceptance or real inference. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 RuntimeProbePolicy environment validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

RuntimeProbePolicy independently enforces the signed environment allowlist (HOME, LANG, LC_ALL, PATH, TMPDIR), runner-aligned per-value and aggregate byte ceilings, strict UTF-8 encodability and NUL rejection. Regression coverage includes unsupported keys, NUL/invalid UTF-8, oversized values and aggregate overflow.

Source commits: 62fa5aa1f6364773677489ad81a226ab191f435c and b4b9f10c25fbb56ee6cc677924f22ec9cd879aee. Regression commits: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb and e1f3153faa1253f9efea80f0143d53f4dcd262ed. Local validation is pending. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 RuntimeProbePolicy argument-vector validation (FOCUSED macOS PASS)

RuntimeProbePolicy now validates directly constructed health/capability argument vectors against runner limits: argument count, empty/NUL values, strict UTF-8 encodability, per-argument bytes and aggregate bytes. Runner-side final validation remains in place. Developer-reported local validation: 18 passed, 11 subtests passed; targeted compileall completed without reported errors; targeted Ruff reported `All checks passed!`. Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; tests: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`; import-order correction: `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`. This does not establish Windows-native or packaged production acceptance. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 RuntimeProbePolicy timeout boundary validation (FOCUSED macOS PASS)

`RuntimeProbePolicy` now rejects NaN and positive/negative infinity and converts timeout normalization failures—including integers too large for float conversion—into the stable `RuntimeProbePolicyError`. Regression coverage exercises all four cases. Developer-reported focused macOS validation: 19 tests passed, 15 subtests passed in 2.78s; targeted compileall completed without reported errors; targeted Ruff reported `All checks passed!`. Source: `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`; test: `dd4bb2ca8396379441247daabe9da8a7d2381930`. This is focused callback-module evidence only. Batch 06 remains OPEN pending Windows-native, release-owned signed probe/trust provisioning, packaged Runtime lifecycle and real inference acceptance. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-22 — Batch 06 Windows-native tests registered (DEFERRED)

Windows validation is not blocked on this assistant's environment: the existing native test suite is recorded for the developer to execute later on Windows. `backend/tests/test_runtime_probe_windows.py` contains five `os.name == "nt"` integration tests covering suspended process assignment to Job Object, configured per-process CPU/memory limits, timeout termination, output-limit termination and descendant cleanup. `backend/tests/test_runtime_probe_runner.py` provides complementary dispatch and limit-structure checks. Exact Windows pytest/compileall/Ruff commands and evidence requirements are recorded in `docs/history/VALIDATION_LOG.md`. The current macOS skip results are not Windows PASS evidence. Windows package/state durability and packaged lifecycle acceptance also remain pending. Batch 06 stays OPEN.

## 2026-11-22 — Batch 06 release-input preflight harness

Source and regression tests for a read-only macOS packaged release-input preflight are committed on `main`. It checks the app-bundled trust config, existing replay checkpoint, signed manifest, exact host target, review metadata and signed probe policy closure. It does not provision trust/replay state, install or execute a Runtime, or claim inference readiness. macOS hard memory isolation remains unsupported and ADR-066 inference separation is preserved. Local pytest/compileall/Ruff are pending; no validation PASS is claimed. Batch 06 remains OPEN. See `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md` and `docs/history/VALIDATION_LOG.md`.


**Latest Batch 06 implementation commit:** `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`. The release-input preflight and regression tests are source-committed; local validation is still pending. No production trust, replay checkpoint, signed manifest, Runtime artifact or inference acceptance is claimed. Batch 06 remains OPEN.


Preflight evidence is deliberately narrow: `release_policy_inputs_verified` does not mean packaged release acceptance. App-bundle code signature, Runtime artifact bytes, real probe execution, install/activation/rollback, macOS memory isolation and actual inference remain independent gates. Local validation is pending.


Latest preflight source/test commits: `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6` and `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. Source review is complete; developer-local pytest, compileall and Ruff remain pending. The five release/acceptance areas are not all closed; Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 preflight validation-driven correction

The developer's first local run reported 1 passed / 3 failed, with the app-state path check masking config/policy diagnostics and rejecting macOS temporary-directory aliases. Ruff reported EXE001, B008 and SIM117. Corrected the validation order, canonicalized existing app bundle/state paths after rejecting symlink leaves, removed the unused shebang and corrected test style. Source/test commits: `7dbea02e075ba9d889180f41597023f41c738227`, `0404de306f01b067dcfd2988ec84831a487b9afd`, `629e99c39eaa86e3c79b38f93d91412693dcd7ed`, `6beb2554c41d9f73b5bfdf53d9a57e6b6489de89`. Corrected local validation is pending; the earlier FAIL is retained as evidence, no PASS is claimed, and Batch 06 remains OPEN.

 Follow-up test fixture assertion now expects the canonicalized state-root path (commit `59942b4068661a7cb7804b2ab69a6379ac06566a`). Corrected local validation remains pending.


## 2026-11-22 — Batch 06 missing-state fixture correction

Second local macOS run: 3 passed / 1 failed; Ruff, compileall and diff-check had no reported errors. The sole failure came from a stale invalid-config fixture in the missing-app-state test, which now mocks valid config parsing so it reaches the intended state-path assertion. Test commit `f78931e750ddf7f723b63acf6fac3ab6f9d22367`. Corrected local rerun is pending; Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 preflight corrected validation (MACOS PASS)

Developer-reported local commands from `backend/`: focused pytest **4 passed in 0.05s**; targeted compileall completed without reported errors; targeted Ruff **All checks passed!**; `git diff --check` completed without reported errors. This closes the focused preflight test/lint/compile validation only. It does not prove production trust/replay provisioning, signed probe policy acceptance against actual Runtime binaries, packaged lifecycle/crash-restart/rollback, Windows-native acceptance, Darwin hard memory isolation, or real inference. Batch 06 remains OPEN. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 packaged acceptance harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Preflight now verifies macOS app-bundle code-signature integrity using the platform `codesign` verifier. Added `backend/scripts/runtime_batch06_acceptance.py` with explicit activation/health/capability/rollback verification against a real already-installed signed Runtime candidate and a separate recovery operation for a fresh process after packaged relaunch. The activation exercise requires a prior LKG rollback target and checks exact restoration. The harness does not provision trust/replay inputs, install/download artifacts, simulate power loss, or change ADR-066 inference routing. Tests and documentation are committed; local pytest/compileall/Ruff/diff-check are pending. Windows-native acceptance, Darwin hard memory isolation, production trust/probe inputs and real inference remain open. Batch 06 remains OPEN. Details: `docs/protocols/RUNTIME_RELEASE_SIGNING.md`, `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`, `docs/history/VALIDATION_LOG.md`.
Packaged acceptance dispatch is now part of `backend/packaged_entrypoint.py`; the macOS PyInstaller script explicitly includes the preflight and acceptance modules. The documented commands invoke the signed app's `Contents/Resources/backend/myagent-backend --batch06-acceptance ...` binary, not source-checkout Python. Entry-point tests were added. Expanded local pytest/compileall/Ruff/diff-check and actual signed app execution are pending. This improves the real package exercise but does not close trust/replay provisioning, Windows-native acceptance, Darwin hard memory isolation or ADR-066 real inference. Batch 06 remains OPEN.
Windows Runtime Probe Job Objects now enforce both a 512 MiB per-process and 512 MiB aggregate job committed-memory ceiling (ADR-105). Structural regression tests are updated; developer-local validation and Windows-native execution remain pending. This is not a complete OS sandbox and does not resolve Darwin hard memory isolation under ADR-104. ADR-066 inference readiness remains separate. Batch 06 remains OPEN.
Added a packaged-backend `provision-replay` operation for the explicit initial sequence-zero checkpoint. It verifies app-bundle signature integrity, reads only the bundled release trust config, requires `--confirm-provision-replay`, and refuses to overwrite existing replay state. It does not fetch a manifest or change trust roots. Tests/local validation and use with a real release-approved trust config remain pending; the checked-in `{}` config is intentionally rejected. Batch 06 remains OPEN. See `docs/protocols/RUNTIME_RELEASE_SIGNING.md`.
Added a packaged `inference-smoke` operation for ADR-066: verify the bundled llama.cpp inventory, candidate metadata, exact artifact digest/size, signatures and arm64 architecture, then execute a real GGUF text-generation request against a supplied local model. The result records response length and SHA-256 only. It does not use UMRMP trust/replay or change routing. Local validation and actual signed app/model execution remain pending; this proves only llama.cpp text inference, not all four engines or Vision. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 07/08 Integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented on main:
- Runtime consent approval now starts a SQLite-backed install operation and returns HTTP 202 with an operation ID. Latest/by-ID status and cancellation APIs are available; installer progress reaches the operation journal. Restarted in-flight operations are marked interrupted, not automatically resumed.
- Flutter polls/restores operation status, displays progress, and offers cancellation. Inactive package installation remains distinct from health check/activation.
- Managed GGUF compatibility is now resolved through a server-owned model inventory path and explicit user-selected task. Runtime profiles are read only from the signed Manifest v2 package model_compatibility declaration; the profile is included in the candidate fingerprint.
- Model-scoped candidate review filters to exact signed compatible candidate identity. Desktop disables install review/approval unless a matching installable candidate exists.
- The unsigned manifest draft CLI accepts explicit model format/architecture/task declarations and signed health/capability probe arguments. A model profile without a complete probe policy is not installable. These claims require release-owner evidence and signing.

**Not accepted yet:** no local Backend/Flutter validation was executed in this environment. The checked-in macOS runtime acquisition config remains {} and no real signed manifest/profile/artifact/replay checkpoint was supplied; actual Runtime download/install therefore remains fail-closed. The inspector remains GGUF-only; Safetensors/ONNX, Ollama/MLX lifecycle adapters, video runtime and inference dispatch remain open. Batch 07/08 is SOURCE IMPLEMENTED / VALIDATION PENDING, not accepted.

Contracts and runbook: docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md, docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md, docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md, docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md, docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md, docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md.


## 2026-11-23 — Latest focused Backend lint evidence

Developer-reported local validation: the exact 14-file UMRMP Batch 07/08 Ruff command, rerun from `backend/` after the source formatting correction, returned **`All checks passed!`**. This is lint-only evidence. Python focused tests/compileall and Desktop formatting/tests/analyzer remain pending; packaged signed-artifact lifecycle and real inference gates are separate. Batch 06 remains OPEN; Batch 07/08 is not yet operationally accepted. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-23 — UMRMP focused Backend + Desktop validation (DEVELOPER-REPORTED PASS)

Developer-reported macOS local validation completed for the focused Batch 07/08 scope: 14-file Backend Ruff **PASS**; seven Python unittest modules **151/151 PASS**; focused Desktop Flutter test **92/92 PASS**; Dart format check **3 files, 0 changed**; targeted Flutter analyze completed with **64 info-level diagnostics** and no reported warning/error diagnostics. A SQLite unclosed-connection `ResourceWarning` occurred during one passing Backend test and remains a cleanup item.

This is focused test/lint/format/analyzer evidence, not full UMRMP operational acceptance. Batch 06 remains OPEN; Batch 07/08 remain OPEN pending release-owned signed trust/replay/artifact inputs and real packaged install/activation/rollback/recovery/inference acceptance. See `docs/00_PROJECT_CONTEXT.md`, `docs/history/VALIDATION_LOG.md`, and `docs/history/CHANGELOG.md`.

## 2026-11-23 — UMRMP open-world model discovery architecture (SOURCE IMPLEMENTATION PARTIAL; VALIDATION PENDING)

The UMRMP product invariant is now explicitly open-world: users may download models across specialties, and the application must discover each model's execution requirements rather than enforce a fixed model/task/engine allowlist. ADR-107 and the UMRMP protocol amendment define trusted format inspectors, open bounded identifiers, exact matching against freshly verified signed Runtime declarations, model-scoped Runtime recommendation, and fail-closed unknown states.

Source changes on main remove the fixed model-task allowlists from Backend API/Desktop service and signed Runtime Manifest compatibility parsing; add open model format/task identifiers; recognize normalized format extensions; and provide an application-owned ModelFormatInspector injection/registration boundary. Regression tests were added for an injected custom format inspector and custom task/manifest declarations.

This is not end-to-end arbitrary-model support yet. The managed inventory/API still has GGUF-oriented assumptions; no non-GGUF format adapter is registered by default; automatic download-completion discovery, model-specific Runtime Management handoff, generic package inventory and per-runtime inference dispatch remain open. Local validation has not been run by the assistant and is pending developer execution. Batch 08 remains OPEN. See ADR-107, the UMRMP contract amendment and UMRMP Runtime Integration Audit.

## 2026-11-23 — UMRMP generic download-to-inference implementation (SOURCE COMMITTED; VALIDATION PENDING)

The previous open-world architecture has been connected through the registered adapter set:

- Hugging Face Discovery now searches without a fixed task filter. Display labels come only from source-declared pipeline metadata; names/tags are not used to guess tasks.
- Non-GGUF repositories are exposed as complete revision-pinned generic model packages. Every file must have a source digest and size; server-side review obtains task/architecture metadata from the pinned revision.
- Durable download records and atomic completion markers persist model metadata. Managed inventory exposes one generic model identity per package revision.
- GGUF and Safetensors have bounded metadata inspectors. Safetensors validates its header and reads architecture from package config; no downloaded model code is executed.
- Runtime capability declarations are filtered against capabilities contributed by trusted registered runtime inference adapters, not a fixed engine allowlist.
- Runtime candidate review filters out engines without a registered inference adapter. Model readiness requires exact active signed Runtime identity, host target/fingerprint and a matching adapter.
- Desktop automatically hands completed packages to Runtime Management, rechecks after activation/rollback, and provides a managed inference action after readiness.
- Generic managed inference dispatch is adapter-based; only GGUF text generation through `llama.cpp-cli` has a concrete adapter today.

**Important limits:** Safetensors inspection is implemented but no Safetensors inference adapter/runtime is registered. ONNX, PyTorch pickle/bin, Diffusers, video and other formats/tasks still need concrete inspectors, signed Runtime package definitions and trusted execution adapters. Arbitrary bytes are not self-describing. Real signed release inputs, ADR-104/105 isolation and local validation remain outstanding. This latest batch has not been locally validated; earlier developer-reported PASS evidence does not cover these commits. Batch 08 remains OPEN.

## 2026-11-23 — UMRMP artifact/task boundary hardening (SOURCE COMMITTED; VALIDATION PENDING; main 981e097922b98c9fea3ac85910c7a434204ced1f)

Generic model packages no longer select the largest file as the model artifact. The managed inventory selects supported GGUF/Safetensors weights deterministically; unsupported or ambiguous packages remain visible but non-runnable. Pinned pipeline task metadata is authoritative, and Desktop preserves exact task identifiers including hyphens. Conflicting client task overrides fail closed. The only concrete managed inference adapter remains llama.cpp-cli for GGUF text_generation; Safetensors discovery is not inference support. Local validation is pending and Batch 08 remains OPEN. Canonical details: [UMRMP audit](docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md), [contract](docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md), [validation](docs/history/VALIDATION_LOG.md).


## 2026-11-23 — ADR-107 focused validation checkpoint

Developer-reported local validation at source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862`: Backend focused suite **227/227 PASS**, compileall over 23 files PASS, Ruff over 15 files PASS; Desktop model presentation **15/15 PASS**, native inference service **95/95 PASS**, formatter check **4 files / 0 changed** after formatting, and Flutter analysis **69 infos / 0 warnings / 0 errors**.

**Acceptance boundary:** ADR-107 focused source regression validation is PASS. UMRMP Batch 08 remains OPEN for production signed trust/replay inputs, real Runtime package installation/activation/rollback/recovery, platform-native isolation, additional inference adapters and packaged end-to-end model inference. Formatter-only local diffs were not committed; unrelated local Backend data remains outside repository changes. See `docs/history/VALIDATION_LOG.md`, `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md` and `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.


## 2026-11-23 — UMRMP Batches 09–13 implementation contract (PLAN RECORDED; UI APPROVAL GATE BLOCKING)

A durable execution plan is recorded at [UMRMP Batches 09–13 Implementation Plan](docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md). The mandatory order is: refresh source audit on current `main` → build the Desktop UI preview first → present the model-scoped engine discovery/compatibility/download/install/activation/health/rollback flow and truthful unsupported/failure states → obtain the developer's explicit UI approval → only then begin Batch 09 through Batch 13 in order. Batch 09 generic model/package inventory; Batch 10 compatible-vs-installable runtime recommendation; Batch 11 real engine adapter/lifecycle integration; Batch 12 uniform Downloaded Models-to-System & Inference Engines workflow; Batch 13 real end-to-end acceptance. All five batches remain NOT STARTED/BLOCKED pending the UI gate. Planning commit: `5af85de7dd2054295dc8122a7a13c303171465a6`. Last known `main` at plan registration: `5af85de7dd2054295dc8122a7a13c303171465a6`. No implementation code or UI has been changed by this plan-recording step; no test result is claimed.


### UI Preview clarification — Discovery Runtime (2026-11-23)

Developer-specified UI behavior is recorded in Section 10 of `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`: each Downloaded Models card displays its inference engine; if the app has not discovered that engine, show **Install inference engine** on that card. It opens **System & Inference Engines** with the selected model context, where a **Discovery Runtime** section presents the model-associated runtime in a Bundled Inference Engines-style card with a bottom **Install** action. Discovery Runtime also supports user-entered runtime search. Only genuinely installed and inventory-confirmed engines may appear in Bundled Inference Engines. Search/discovery, compatibility, trust, installability, installation, activation, health and readiness must remain distinct. No fake install progress or success: before real operation contracts exist, the UI must label the flow as preview-only. This remains part of the mandatory UI gate before Batch 09.


## 2026-11-23 — Discovery Runtime UI Preview source implemented (LOCAL VALIDATION / DEVELOPER APPROVAL PENDING)

The first UI Preview source slice is committed on `main`. Downloaded Models cards display known engine identity/status and expose **Install inference engine** when no engine is discovered; this navigates to System & Inference Engines with selected model context. The System page now has **Discovery Runtime** cards from real model-scoped compatibility responses, a search field that filters those candidates, and an Install CTA that enters the existing exact signed-candidate review and explicit-consent flow. Global catalog-wide runtime search remains unconnected and is disclosed in the UI. Installed managed runtimes appear in the Bundled Inference Engines area only after real operation/installed-inventory confirmation; Installed and Active are separate. The bundled build manifest is unchanged and its engines remain unverified/not packaged.

Source commits: `23e7a05ad457ee765985939841a71118a266c6fb`, `f28e3a16b54213a99e959aae35850fba60f2f68b`, `bf8efb14d799dd19bdd623062546b7e0a916fc3e`, `fb7956e74f251cac70da5acd72f3403d46a96481`, `a678c36f09d5d7fd8ce67da37879433084115acd`, `031ad2b7b01bfea463ed51b856065fa2520632fd`. New widget tests are committed but have not been run by the assistant. Local Dart formatting, focused Flutter tests/analyzer and manual UI verification remain pending. Developer review/explicit UI approval remains pending; Batches 09–13 backend/operational implementation remain blocked. Detailed behavior and commands: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and Section 11 of `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`.


### Discovery Runtime preview follow-up — exact Active identity (2026-11-23)

The installed managed-runtime card now labels a runtime ACTIVE only when both runtime ID and version exactly match the active-runtime pointer. Missing identity data cannot produce a false ACTIVE badge. Source commit: `7d9aab37678edb07da017c4422a30a91d1c5faa0`; Changelog update: `21725ec0c81585753744938823d06fe4c754ddcb`. Current main at this note: `21725ec0c81585753744938823d06fe4c754ddcb`. Local validation and developer UI approval are still pending; Batch 09–13 remain blocked.


### UI Preview final source point — 2026-11-23

Latest Discovery Runtime preview source correction: `e2b2b34e471a698bd74f889a3a6868f808dd7e8b` (task-label rendering); plan ledger update: `ed02b05343ddc26e57d65acc086a5638c7530792`; Changelog: `524c4164099c0c0fb21f8ce52f7789121978f6cb`. Current `main` at this context update: `524c4164099c0c0fb21f8ce52f7789121978f6cb`. Source review confirms the Discovery Runtime section, model-card handoff, signed candidate review gating, installed-runtime inventory cards and exact ACTIVE identity guard are present. No local formatting/test/analyzer execution is claimed. Developer local validation and UI approval remain pending; Batch 09–13 are blocked.


### Independent Model/Runtime Storage follow-up — recovery alias correction (2026-11-23)

Focused developer-local validation reported 52 tests: 49 passed, 2 errors and 1 failure. The errors were caused by strict equality between a resolved parent and a macOS non-canonical path alias during startup recovery. The failure was caused by a test fault-injection path comparison that did not account for installer canonicalization. The correction canonicalizes the existing state root/runtime parent in recovery and compares canonical paths in the fsync test. Local revalidation remains pending; no PASS is claimed.


### Independent Model/Runtime Storage — focused Backend tests PASS (2026-11-23)

Developer-reported focused Backend validation passed **52/52 tests** after the recovery alias correction. Ruff identified one I001 import-format issue in runtime_bootstrap.py; that import has been reformatted. Ruff recheck is pending, and Desktop validation remains outstanding. This is not full managed Runtime installation or end-to-end inference acceptance.


### Independent Model/Runtime Storage — Desktop partial validation (2026-11-23)

Developer-reported Backend Ruff passed and Desktop service tests passed 96/96. Flutter analyze printed 56 info-level suggestions with no warning/error severity shown; exit status was not explicitly captured. The Dart format check identified all three target files as needing formatting, and `--output=none` meant no changes were written. Desktop formatting is still pending; full managed Runtime E2E is not established.


### Validation scope decision (2026-11-23)

Dart formatting is not required for this batch per developer direction; no format-only edits are planned. Flutter analyzer info-level suggestions are accepted as non-blocking. Backend focused tests (52/52), Backend Ruff, and Desktop service tests (96/96) are developer-reported PASS. This does not establish full managed Runtime install/activation/model-inference E2E acceptance.


## 2026-11-24 — Repair duplicated Native Inference screen class body (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop analyzer report exposed a malformed splice in `native_inference_screen.dart`: a byte-for-byte duplicate of 3,914 source lines had been inserted between the Runtime Discovery search method and its continuation. The duplicate also contained a second `NativeInferenceScreenState` method body and a misplaced duplicate painter declaration, prematurely closing the State class. The repair removes only that exact duplicate block, restores the split task-slug regular expression using the Backend's `[a-z][a-z0-9._-]{0,127}` contract, and leaves one canonical copy of each method and painter. No model/runtime behavior is intentionally changed.

Developer-reported Flutter analysis failed before this correction with cascading scope errors and duplicate declarations. Re-run focused Flutter tests and targeted `flutter analyze`; no local validation PASS is claimed for this correction.


## 2026-11-24 — Runtime Discovery method continuation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The prior splice repair removed the duplicate class body but left the Runtime Discovery method's split expression incomplete. This follow-up restores the complete task-slug validation, conditional assignment, source-status update and `setState` closure. The remaining class body is retained once. Local Flutter analyzer and focused test results are still pending.


## 2026-11-24 — Remove residual duplicate task assignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Final source inspection found one residual duplicated assignment in the reconstructed Runtime Discovery method. The duplicate line is removed; the method now has a single task assignment followed by the anchored task-slug check, source-status update, and complete async error/finally handling. Local Flutter validation remains pending.


## 2026-11-24 — Fix Runtime Discovery const-expression compile errors (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Desktop validation after the Native Inference screen splice repair found three compile-time const-expression issues in `discovery_runtime_section.dart`: interpolated managed-model metadata was placed inside a const widget subtree; `OutlinedButton.icon` was incorrectly invoked as const; and a conditional `widget.task` expression was placed inside a const Text. Removed only those invalid const qualifiers while retaining const on static child values. Existing focused widget coverage exercises upstream results with managed model metadata and unknown task. Developer-reported service suite reached 100 passing tests, but both focused test files failed to load because the shared screen dependency did not compile. Targeted analyzer reported 2 errors and 63 info-level lints. Re-run analyzer and both focused Flutter test files after pulling; no Desktop PASS is claimed.


### Universal Runtime Discovery Desktop widget-test follow-up (2026-11-24)

Developer-reported validation on `f06ec469616bc3177c90f1e7ef410cb1b4b3aaec`: targeted Flutter analysis completed with **62 info-level diagnostics and no warning/error diagnostics**. The focused Flutter run reported **106 passed / 2 failed**. Both failures are isolated to `discovery_runtime_section_test.dart`: the install action was tapped while below the 600 px test viewport, and the upstream Ollama card intentionally renders the same label for both project name and vendor. The test now scrolls the install action into view before tapping and explicitly expects the two name/vendor labels. Re-run the focused Flutter tests and analyzer after pulling this test-only correction. Dart formatting is not a gate. No Desktop validation PASS is claimed yet.


### Universal Runtime Discovery — Backend focused validation PASS (2026-11-24)

Developer-reported validation on `main` baseline `cadd470321a985d9b3b58927f9baeb772752db64`: targeted Ruff passed (`All checks passed!`), the two Runtime Discovery unittest modules passed **10/10**, and targeted compileall completed without diagnostics. This closes only the focused Backend discovery validation gate. It does not establish GitHub Release asset acquisition, generic installer adapters, signed package installation, activation, model readiness or end-to-end inference.


### Universal Runtime Discovery — GitHub Release metadata endpoint (SOURCE COMMITTED; LOCAL VALIDATION PENDING, 2026-11-24)

Added `GET /api/v1/native-inference/runtime-discovery/releases/latest?repository=...` for exact official upstream repositories. The endpoint exposes latest stable release identity and bounded asset metadata, filters URLs to the exact repository's HTTPS GitHub release-download path, and labels publisher-provided SHA-256 as unverified. It does not infer platform/architecture, download artifacts, or authorize installation. Focused tests were added; local validation is pending.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 2026-11-24 — GitHub Release metadata discovery focused Backend validation PASS

Developer-reported local validation on `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`: targeted Ruff passed, Runtime Discovery service/API tests passed **15/15**, and targeted compileall completed without diagnostics. This closes focused Backend validation for the read-only latest Release metadata endpoint only. No artifact acquisition/verification, installability, managed Runtime lifecycle, model readiness or end-to-end inference is claimed.


## 2026-11-24 — Universal Runtime Extension Platform foundation (BATCH 1 SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The product direction is no longer a fixed list of Runtime engines. ADR-111 defines a Universal Runtime Extension & Management Platform: signed versioned Runtime Descriptors, dynamic source connectors, host/dependency resolution, declarative installation plans, signed sandboxed Extensions for unsupported behaviors, standard inference protocols and the existing UMRMP Manifest v2 lifecycle as the sole managed installation/activation boundary.

Repository gap analysis and the four-batch plan:
- docs/architecture/ADR-111-universal-runtime-extension-platform.md
- docs/protocols/RUNTIME_EXTENSION_CONTRACT.md
- docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md
- docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md

Batch 1 adds the strict bounded Descriptor v1 parser and regression tests; developer-reported focused validation passed (13/13 tests, Ruff and compileall). Batch 2 source adds a Runtime-ID-independent trusted-core connector registry, bounded discovery, source-kind/origin binding, unverified discovery state, host requirement/target evaluation and deterministic dependency-first planning. Batch 2 local validation is pending. Neither batch verifies publisher signatures, downloads artifacts, executes installers, installs packages or establishes readiness. Main source commit: d3c3a50453f6018303199516ceed312967269c05.


## 2026-11-24 — Universal Runtime Extension Platform Batch 1 validation and Batch 2 source

## 2026-12-04 — ADR-080 CU-I.1 validation update

Developer-reported focused native-ingress pytest rerun: 101 passed with one AnyIO deprecation warning; targeted compileall completed without diagnostics. The final Ruff I001 import-order finding was corrected in source commit `35d6243c`. Final Ruff and post-correction pytest/compileall reruns remain pending; do not mark validation fully complete yet.

## 2026-12-04 — ADR-080 CU-I.2 focused validation PASS

Developer-reported post-correction local Backend validation: targeted Ruff across the seven CU-I.2 modules passed with **All checks passed!**; targeted pytest passed **85 tests and 11 subtests**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.71s); and `python -m compileall -q .` completed without diagnostics from `backend/`. This closes the focused local regression/lint/compile gates only. Live remote Provider calls, full all-four protocol end-to-end acceptance, structured-output/mediator routes, Desktop integration and full CU-I acceptance remain unproven/open. Structured-output and mediator routes remain disabled.

## 2026-12-04 — ADR-080 CU-I.3 structured-output decoder foundation (SOURCE COMMITTED; TRANSPORT WIRING/VALIDATION PENDING)

Added the strict OpenAI Chat Completions structured-output response decoder and regression tests. It emits the existing canonical ProviderToolCall, rejects duplicate JSON keys, trailing prose, unknown fields/Tools, schema-version drift, invalid arguments and multiple choices, and is accepted through the existing provenance-bound ingress with `structured_output` origin. Production route selection, explicit capability/configuration, outbound `response_format` projection and AgentContainer composition remain pending. Tests are committed but not yet developer-run; no PASS is claimed.
## 2026-12-04 — ADR-080 CU-I.3 source-wired status (LOCAL VALIDATION PENDING)

The CU-I.3 OpenAI strict structured-output route is now source-wired behind explicit trusted Provider configuration computer_use_tool_mode=structured_output; native remains the default. The mode is carried through the capability profile and Session-bound lease, AgentContainer selects a decoder bound to the negotiated Tool set, ProviderToolTurn emits an immutable strict JSON-Schema response_format, and DynamicHTTPProvider enforces mode agreement and sends it without native tools. Responses reuse ProviderToolCall v1, provenance-bound ingress and Request-bound admission. No automatic fallback or new execution authority is added.

Focused regression tests are committed but local pytest, Ruff and compileall have not been run for this source revision. CU-I.3 is SOURCE-WIRED — VALIDATION PENDING, not PASS. Live Provider compatibility, mediator orchestration, primary continuation, Desktop disclosure and full ADR-080 acceptance remain open.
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

CU-I.4 source and regression tests are committed on `main`: explicit opt-in mediator configuration, immutable separate mediator role/Provider/Model identity, independently reconstructed Provider fingerprint, reviewed text protocol/runtime validation, explicit configuration revision and ephemeral configured-credential availability checks. Missing/disabled configuration remains off; invalid, stale, unsupported or unavailable mediator selections fail closed. No mediator call, Tool admission/execution, approval, fallback or primary Session identity change is introduced. Developer-local validation is pending. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and the ADR-080 amendment.


## 2026-12-04 — ADR-080 CU-I.4 focused local validation checkpoint

Developer-reported local Backend validation for the CU-I.4 mediator profile and Provider Tool regression selection: pytest **132 passed, 48 subtests passed, one non-failing AnyIO `PytestRemovedIn10Warning`**; targeted Ruff **All checks passed!**; and `python -m compileall -q .` completed without diagnostics. This closes only the focused mediator configuration/identity resolver source, regression, lint and compile gates. It does not establish live mediator Provider calls, prompt projection/orchestration, intent admission, primary continuation, fallback, Desktop integration/disclosure or full ADR-080/CU-H acceptance. No dispatch or execution authority is enabled. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-04 — ADR-080 CU-I.5 constrained mediator orchestration (SOURCE COMMITTED; VALIDATION PENDING)

The Backend now has a bounded mediator orchestration service and a RequestWorker handoff selected only when trusted primary Tool negotiation returns an empty advertised Tool set and an explicit, distinct mediator profile resolves. The mediator receives the exact Task text plus Backend-validated postconditions, authorized application IDs and closed Registry schemas; credential-like Task text is rejected. Protocol-specific transport enforces a 2,048-token ceiling, 8 KiB input/output text limits and a maximum 15-second deadline across OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. A durable Request-fenced Session attempt event is committed before submission and prevents replay after uncertain outcomes. Exactly one strict versioned intent is decoded, Backend provenance/call identity is created, and the existing Request-bound admission and TrustedProviderToolConsumer remain the only consumer route. Source and regression tests are committed; local pytest/Ruff/compileall validation is pending. CU-I.6 primary continuation, CU-I.7 Desktop disclosure and integrated/live acceptance remain open.


---

## 2026-12-05 — ADR-080 CU-I.5 mediator transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Corrected the mediator HTTP transport's missing JSON import, nested async context-manager lint, and non-object response exception type; added a mocked streaming regression. ProviderBridge retains its intentional fail-closed mediator exception boundary with an explicit lint rationale. Local pytest/Ruff/compileall remain pending; no live Provider acceptance or full ADR-080 completion is claimed. See the CU-I contract and Validation Log.


## 2026-12-05 — ADR-080 CU-I.5 targeted validation update

Developer-reported focused CU-I.5 pytest: **83 passed, 11 subtests passed**, with one non-failing AnyIO warning; targeted compileall completed without diagnostics. Following two final import-only Ruff corrections, the eight-file targeted Ruff check reported **All checks passed!** and the corrections were pushed in commit `8c51481094cb2d16ab6d73007882858f93c99a8d`. Pytest and compileall have not been rerun after those import-only changes; exact-HEAD reruns remain pending. CU-I.5 live Provider acceptance, CU-I.6 primary continuation, Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. Details: `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`, `docs/history/VALIDATION_LOG.md` and `docs/00_PROJECT_CONTEXT.md`.


## 2026-12-05 — ADR-080 CU-I.5 focused local validation PASS

Developer-reported local Backend validation after the final import-only source corrections: focused pytest **83 passed, 11 subtests passed**, one non-failing AnyIO warning; targeted Ruff on HTTP transport/ProviderBridge and the full eight-file selection both **All checks passed!**; targeted compileall completed without diagnostics. Focused local CU-I.5 pytest/lint/compile gates are now PASS. Live Provider acceptance, CU-I.6 primary continuation, CU-I.7 Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. See `docs/history/VALIDATION_LOG.md` and the CU-I contract for exact scope.


## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The existing successful read-only `observe_application` Tool Result path now persists a durable Session continuation claim before dispatching the next turn. The claim binds the exact Request, Session, iteration, Provider interaction, Tool Call ID, canonical Tool Result digest and primary Provider/Model/fingerprint. RequestWorker verifies the immutable primary identity before the claim and again before preparing the next Provider turn through the existing RequestWorker → ExecutionEngine → ProviderBridge path. Duplicate/uncertain continuation is not replayed; the claim is never cleared. Observation remains untrusted data, while Operation proposals continue to require explicit approval and existing CU-E verified feedback. Regression source is committed; developer-local pytest, Ruff and compileall are pending. CU-I.7 Desktop disclosure and full ADR-080/CU-H acceptance remain open. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-04 — ADR-080 CU-I.6 focused local validation PASS

Developer-reported local Backend validation after pulling source commit `536639defee6a5e501d1d7ce4a45890004c5016a`: focused pytest **85 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`; targeted four-file Ruff **All checks passed!**; targeted compileall completed without diagnostics. A subsequent Ruff auto-fix removed one redundant blank line only; this formatting-only change was pushed in commit `1fcbdb980b82c0bb1a837f410d5f9257af35c980`. CU-I.6 focused local validation is PASS. This does not establish live Provider acceptance, CU-I.7 Desktop disclosure/integration or full ADR-080/CU-H acceptance. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence scope.


## 2026-12-04 — ADR-080 CU-I.7 Desktop controls source checkpoint (LOCAL VALIDATION PENDING)

Added Settings → Computer Use Tool Calling with exact primary Provider selection, explicit default-off mediator opt-in and exact separate compatible mediator Provider/Model selection. Desktop eligibility is limited to enabled text-capable Providers with a reviewed API/Ollama protocol and one unambiguous configured model. The exact mediator identity and a fresh configuration revision are stored in the primary Provider's existing `computer_use_mediator` configuration. Backend remains authoritative for runtime, credential, fingerprint and Session validation. Focused policy and widget regression source is committed.

Local Dart formatting, Flutter tests and analyzer remain pending. The UI discloses route precedence but deliberately does not infer the active route. A Request-bound Backend route-diagnostics contract is not yet exposed to Desktop, so active Native/Structured Output/Mediator status and per-interaction unavailable reasons remain open CU-I.7 work. CU-I.7 is partial, not PASS; CU-I.8 integrated/live acceptance and full ADR-080/CU-H acceptance remain open. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`, `docs/desktop/DESKTOP_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-05 — CU-I.7 Desktop validation feedback and correction

The first developer-local Widget test failed on pre-fix checkout `a1ade35807fe116e780927fc82c6936b1e8973b3`: Flutter raised the ListTile-under-DecoratedBox painting assertion for the mediator SwitchListTile, so the opt-in key did not render. Analyzer reported two info-level deprecated dropdown `value` uses. The switch now has its own transparent Material surface; both dropdowns use `initialValue`; the Widget fixture asserts the provider-list endpoint and `include_disabled=false`. Corrective source commits: `46a1a5b5069e6440aa409d2eb95a349713a128dc` and `767d4133cf533326ed3fe3bd34aec84f3baa4a39`. Post-fix Dart format, Flutter tests and analyzer are not yet validated. CU-I.7 remains partial, with Request-bound active-route diagnostics and integrated/live acceptance open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-05 — CU-I.7 Backend focused validation checkpoint

Developer-local Backend evidence is now complete for the focused route-diagnostics slice: pytest **53 passed, 8 subtests passed** (one non-failing third-party warning), targeted Ruff **All checks passed!** after the comment-only RUF100 correction, and targeted compileall completed without diagnostics. Pytest/compileall preceded that comment-only correction; Ruff was rerun afterward. This is focused Backend validation only. Desktop Task Execution Viewer tests/formatter/analyzer, integrated/live routing, and full ADR-080/CU-H acceptance remain open. Detailed commands and scope are in `docs/history/VALIDATION_LOG.md`.

## 2026-12-05 — Diffusers Desktop focused Flutter validation update

The duplicate method block at the end of `desktop/lib/services/native_inference_service.dart` has been removed on `main` (source commit `65576f6db070a9ba459b20cf1008e025ab2b4c02`). Developer-reported focused Flutter tests passed: **150 tests**. Targeted analyzer completed with 86 info-level diagnostics and no error-/warning-level diagnostics in the supplied output. Dart format validation remains pending; this is not a zero-lint analyzer result. macOS signed XPC Worker capability acceptance and end-to-end Diffusers wheel acquisition, SHA-256 verification and installation remain unaccepted. Backend installability stays fail-closed until XPC acceptance passes. See `docs/history/VALIDATION_LOG.md`.



## 2026-12-05 — CU-GGUF-1 Legacy Operation / new Task boundary (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

New Composer Computer Use Task submission now performs an independent fail-closed eligibility check at `_sendComputerUseTaskPrompt`, in addition to the model-selection projection. Local GGUF remains ineligible for new Task-level Tool transport, including when a GGUF Provider is mislabeled with the Ollama protocol. Persisted Operation continuation is separate: the new binding policy accepts an existing Local GGUF Operation only when its immutable Provider ID and model ID match the configured Provider ID and GGUF model-path basename. The shared Operation service/runner, approval, digest, Action admission and Backend execution boundaries remain unchanged. GGUF continuation remains text-only; no Tool adapter, fallback or new execution capability is added.

Focused regression source covers new-Task GGUF rejection (including protocol spoofing), exact persisted GGUF Provider/model binding, and rejection of changed or missing identities. Developer-local Flutter tests, formatter, analyzer and `git diff --check` have NOT been run in this environment. CU-GGUF-1 is SOURCE IMPLEMENTED — VALIDATION PENDING, not PASS. See `docs/desktop/CU_GGUF_1_LEGACY_TASK_BOUNDARY.md`.


## 2026-12-06 — Diffusers consent revalidation timeout correction (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Direct PyPI Diffusers approval request now uses a 180-second client deadline, matching the long-running source/XPC revalidation performed again by the Backend at consent time (the generic decision path previously timed out after 20 seconds, while Diffusers review already allowed 150 seconds). The UI now displays an explicit revalidation/progress message while the approval request is pending. The service timeout is configurable and has a focused regression test. Source commits: `5cf3d646bafd0a841d94f1b5a066b8195c64a10d`, `0a6f176741467810a625d0945597a98b14bb9aef`, `999a523b40894a42e2487b11a44089c06a868d46`. Developer-local Flutter test/analyzer validation and real in-app Diffusers acquisition/install remain pending; no download or installation success is claimed.


## 2026-12-06 — Offline Runtime Runner relay pipe draining (SOURCE IMPLEMENTED; VALIDATION PENDING)

The Runner now drains helper stdout and stderr concurrently while the helper process is running. This removes the prior wait-before-read pipe deadlock condition. Captured output remains bounded to 1 KiB stdout and 4 KiB stderr; bytes beyond either cap trigger helper termination while the pipes continue to drain/discard. The drain phase has a bounded post-exit wait and fails closed if EOF is not observed. RunnerTests adds inclusive-boundary and negative-size regression coverage for the output limits. This is a relay transport hardening prerequisite only: it does not yet move Backend wheel staging, runtime-output collection, or cleanup out of direct App Group filesystem access. XPC execution/install gates remain unchanged and disabled. macOS XCTest/build validation is pending.


## CU-GGUF.2 focused API/process-cleanup validation update — 2026-12-06

Developer-reported local macOS/Python 3.14 evidence now closes the previously pending focused API-boundary and child-process cleanup regression checks: **10 pytest tests and 5 subtests passed**, targeted Ruff reports **All checks passed!**, and targeted compileall completed without diagnostics. A single non-failing AnyIO `PytestRemovedIn10Warning` was emitted. This is focused validation only; full Backend suite, live llama-server with a real GGUF model, and integrated Computer Use acceptance remain outstanding. Exact commands and scope are recorded in `docs/history/VALIDATION_LOG.md`.


## CU-GGUF.2 process-cleanup hardening — 2026-12-06

A source audit identified that a second cancellation during the cleanup await could interrupt llama-server termination/reaping. The service now runs cleanup in a shielded task, consumes repeated cancellation only while cleanup completes, and retains final capacity release. A focused regression covers the second-cancellation/SIGKILL/reap path. Source is committed; developer-local pytest/Ruff/compileall are pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-06 — CU-GGUF.2 bounded response streaming validation

The GGUF Computer Use completion adapter now streams the HTTP response and enforces an 8 KiB body ceiling before JSON parsing, stopping as soon as the limit is exceeded. Developer-reported macOS validation closes the focused API/inference selection: **12 pytest tests, 5 subtests**, Ruff clean, and compileall clean; one non-failing AnyIO deprecation warning remains. Full Backend and real llama-server/real-GGUF acceptance are still open. See docs/history/VALIDATION_LOG.md.


## 2026-12-06 — CU-GGUF.2 TCP port race removed

The GGUF Computer Use runtime no longer probes and releases an ephemeral TCP port before process startup. It uses a private, unique Unix socket path and HTTPX UDS transport instead; the private directory is removed only after child cleanup. A focused regression checks that no TCP port is passed and the client is bound to the exact socket. Local validation and compatibility with the actual bundled llama-server remain pending.


## 2026-12-06 — DRX-01.4 focused regression source committed

Backend tests now explicitly reject truncated Runtime Output frame prefixes, streamed file digest mismatches, and trailing bytes, and assert cleanup of the request-owned private output tree. Existing Backend and Runner regression coverage includes successful stream transfer, App Group access prohibition, bounded framing/exact EOF, manifest/path rejection, Helper failure/stage discard, timeout and cancellation. Source commits: `3f8e83db043ca787c0b2c3e8ec926ddbebbe4033`, fixture correction `27b09351754ef1771008254dfb68edee72dda484`; contract/context/changelog sync commits follow. DRX-01.4 local focused unittest/Ruff/compileall remains pending on exact main HEAD; no PASS is claimed. Signed end-to-end XPC streaming and real Diffusers installation remain unvalidated.

## 2026-12-06 — CU-GGUF.2 opt-in bounded runtime diagnostics

The real llama-server acceptance test now has opt-in, error-level stderr capture with continuous draining and an 8 KiB in-memory tail, so a failed strict-schema request can expose the underlying server diagnostic without changing the public error contract. Production inference leaves this capture disabled. The change is committed; local validation and a successful real GGUF completion are still pending. See docs/00_PROJECT_CONTEXT.md, docs/protocols/LOCAL_GGUF_INFERENCE.md and docs/history/VALIDATION_LOG.md.


## 2026-12-06 — CU-GGUF.2 API-key binding regression validation

Developer-reported local macOS/Python 3.14 run of `python -m pytest tests/test_gguf_computer_use_inference.py -q`: **9 passed** in 0.20s, with one non-failing AnyIO CallSpec2 deprecation warning. The tested regression verifies the generated per-process API key has the expected minimum length and that the exact key is used in the Bearer Authorization header. This is unit/mock evidence only, not live authentication or strict-schema runtime acceptance. ADR-138 remains OPEN / BLOCKED; the llama.cpp pin, build lock, manifest and verifier remain unchanged. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.


## 2026-12-06 — Diffusers macOS Seatbelt focused validation update

Developer-reported Apple Silicon macOS / CPython 3.14 focused pytest results on source commit `0d0d76e198bb8bc0dba21982b61d053e0d323837`:
- `tests/test_diffusers_offline_sandbox.py`: **17 passed**, one non-failing AnyIO deprecation warning. The macOS integration case successfully created a no-pip private staging venv and executed the staged Python through the Seatbelt runner.
- `tests/test_diffusers_offline_runtime_installer.py`: **18 passed**, one non-failing AnyIO deprecation warning. Installer package commands in these regression tests are mocked; this is not a real installation.

The focused Seatbelt smoke and Installer regression gates are PASS. Real wheel installation, Managed CPython/XPC Worker execution and Runtime Output handoff, package-traffic network-denial, Registry activation, Diffusers/Torch imports and MPS image generation remain unvalidated. Security review and publisher/signature gates remain closed. Exact evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Diffusers XPC stage adapter focused validation

Developer-reported Apple Silicon macOS / CPython 3.14 run from `backend/`: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v` completed with **21 tests, OK** in 7.594s and no warnings. Coverage includes streamed wheel transfer, fixed Worker command order, capability-probe checks, cancellation/cleanup, Runtime Output streaming and rejection of digest mismatch, truncation, trailing bytes and traversal. This closes the focused Backend XPC-stage adapter unittest gate only. It is not a live signed XPC Worker execution or real installation; actual wheel installation, network-denial under package traffic, Registry activation, Diffusers/Torch imports and MPS image generation remain unvalidated. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Diffusers XPC helper diagnostic validation update

The Backend XPC-stage adapter now retains at most 4 KiB of Helper stderr while draining it and exposes only fixed allowlisted Runner/Worker diagnostic tokens. A test-fixture escaping error was corrected; the developer-reported focused macOS unittest selection now passes **22 tests in 7.124s**. This remains unit/fake-transport evidence, not proof of live XPC execution or Diffusers installation. Real wheel installation, Runtime activation, imports, MPS inference and image generation remain open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-06 — Diffusers XPC helper diagnostic validation completed

The bounded 4 KiB Helper stderr diagnostic change and newline-fixture correction now have developer-reported local focused validation: **22 unittest tests passed** in 7.124s; targeted Ruff returned `All checks passed!`; targeted compileall completed without diagnostics. This closes only the Backend adapter unit/lint/compile gate. Live signed XPC execution, actual wheel installation, Runtime activation, `torch`/`diffusers` imports, MPS inference and image generation remain unvalidated. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.


## Computer Use Provider ID validation follow-up — 2026-12-06

The Debug Desktop failure `provider_id is invalid` was caused by a concrete length-contract mismatch: Provider API IDs allow up to 100 characters, but the trusted Computer Use capability profile allowed only 64. The four developer-reported GGUF Provider IDs have lengths 31, 73, 69 and 71; three were rejected. The profile now accepts canonical Provider IDs up to 100 characters while adapter IDs remain independently limited to 64. Added regression coverage for the reported long-form IDs, 100/101-character boundaries, invalid characters and adapter bound. No persisted Provider ID, Session destination binding, fingerprint, model configuration or inference engine was changed. Commits: `d433cebd51373febbd9401ac58d2ca6dbf854002`, `69a5738cb78ac41a5462ecf21b6c06c7697f8800`. Local tests/static checks and live Debug Desktop retest are pending; do not mark Computer Use or CU-GGUF.2 fully accepted.

## 2026-12-06 — Diffusers Desktop offline bundle selection source state

Main source commit `3ca8b59cb230687f280453c154ce2c02a0031e2f` wires the Diffusers engine card to a local release-bundle ZIP picker and the existing authenticated offline-bundle review API. Desktop stages a private temporary copy, computes SHA-256 and validates the returned candidate's archive binding, CPython 3.14/macOS arm64 CPU target and non-installable trust state. PyPI acquisition is no longer the primary action from the Diffusers card. Regression tests were added for digest binding, fail-closed response validation and UI lock presentation.

**Validation status:** NOT RUN after this source commit. Flutter format/tests/analyzer and local macOS review remain pending. The UI deliberately does not bypass human wheel security review or the Seatbelt deny-network preflight; actual installation, Registry activation and MPS image generation remain unverified.


## Latest Desktop UI correction (2026-12-08)

`desktop/lib/screens/settings_hub_screen.dart` now uses a vertically scrollable Settings Hub content area, a minimum-size content column, and a card height bounded by the available viewport. This addresses the user-reported 60 px bottom `RenderFlex` overflow. Local formatter/analyzer/test validation is pending; no validation PASS is asserted.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. The handler uses a typed `TrustedToolHandlerError` base; arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.


A follow-up source review removed a duplicate import introduced during the Ruff cleanup. Final local lint/test verification is still pending.

## 2026-12-08 — Computer Use localized app launch resolution

The Semantic Layer and macOS adapter now share the exact known-application alias map. Persian `ماشین حساب` resolves to `com.apple.calculator`; known apps launch through `open -b` and their running state is checked by bundle identifier. Unknown names are preserved without guessing. Regression tests cover the Persian intent, unknown-name preservation, and bundle-ID dispatch. Source commits: `86e07088694bc87a973a1b6f431fa041a7264cc7`, `61f15b68c9b76a67c9397d9202074b3269e40d8f`, `950f8846fd3461e6c757c69cebd07919711e54f8`; test commits: `3fc07269e9d8f29471b413382fe4cbfeec31d697`, `454e36517dc086679055e3cd4dbbc73a613a15af`, `1c894e9734076858b050c5fb45710416d00c1d29`. Local and live validation are pending; no PASS is claimed.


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


### Validation maintenance — 2026-12-09 (Ruff import order)
- The developer's latest Ruff output showed the exact required grouping: `import re`, `import threading`, then `from collections.abc import Iterable` after a blank line.
- Corrected `backend/agent/computer_use/application_intent.py` to match that diagnostic in commit `a6bbab0329387f65e8b00939ec866138634ec1ca`.
- Local Ruff confirmation is pending; do not record lint as passed until the developer reruns it.


### Validation maintenance — 2026-12-09 (Ruff I001 follow-up)
- The latest developer Ruff diagnostic showed no import reordering; its suggested diff removes one excess blank line between the final import and `_ENGLISH_LAUNCH`.
- Removed that extra blank line in `backend/agent/computer_use/application_intent.py`, commit `22d818377cd8a71368417103be9162660eeede57`.
- Awaiting developer-local Ruff rerun; no lint PASS is claimed.


## 2026-12-09 — VG-02.5 typed stage planner foundation (LOCAL VALIDATION PENDING)

A pure typed video stage planner is now committed at `backend/agent/inference/video_resource_planner.py`. It models CPU/Metal/ANE capability, explicit qualification, per-stage working-memory estimates, host RAM reserve and backend memory budget. Unknown/unqualified accelerators fail closed, and CPU fallback is only considered when declared by the stage. Focused regression tests are added. The planner is connected to scheduler admission and CPU module-level adapter assignments within the monolithic CLI. Independent stage processes, measured accelerator working-set estimates, trusted accelerator Runtime/model qualification and local validation remain open.

## 2026-12-09 — VG-02.5 scheduler and planner test update

The developer's local macOS run after pulling `f9e6f8038` passed `python -m unittest tests.test_video_generation_scheduler tests.test_video_resource_planner`: **30 tests, OK**. The test fixture correction preserves strict canonical stage-order enforcement in the planner. This is focused unit-test evidence only and predates the later scheduler-to-adapter integration. CPU module-level planning is now implemented; Metal/ANE qualification, real model inference and hardware acceptance remain incomplete. Exact evidence is recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-12-09 — CU-J.0 developer validation update

The developer reported a local macOS/Python 3.14 run with 58 focused pytest tests passing across the Operation contract/API/Provider Tool definition suites; targeted compileall and git diff-check also completed without diagnostics. The initial Ruff run found UP035, UP037, I001 and SIM117. These four findings were corrected on main in source commit `e8925d49f52968874d5a277985e0ce3a6448a975` and test commit `f2d00b5205585681be3aad16ac4a9b4390e3120b`. Because all reported local checks predate those corrections, post-correction Ruff/pytest/compileall/diff-check reruns remain pending. The pytest run emitted one non-failing AnyIO deprecation warning. Do not mark the CU-J.0 local validation gate closed until the rerun is reported.


## 2026-12-09 — CU-J.0 final local validation follow-up

The developer reran the focused macOS pytest selection after pulling `896deb03fbf6cb15d321f563c78df3c98f9db2bf`: **58 tests passed**. Targeted compileall and repository-root git diff-check completed without diagnostics. Ruff found one final I001 import-order issue in `backend/agent/computer_use/operation_models.py`, corrected on main in `c65f347d87b8e2e10b8a61d2b5d9777d29872951`. The reported pytest/compile/diff evidence predates this formatting-only correction; final Ruff rerun is pending. Do not mark the complete CU-J.0 local validation gate closed until Ruff passes on the corrected HEAD.


## 2026-12-09 — CU-J.0 local validation CLOSED

The developer confirmed final targeted Ruff **All checks passed** after pulling `46e84475bf387d227acda7b2459f6c2e98ca87f9`. The associated focused pytest run passed **58 tests**, and targeted compileall plus repository-root diff-check completed without diagnostics. The final source adjustment was import-order-only. CU-J.0 focused local validation is closed; live macOS/TCC/ScreenCaptureKit/Provider acceptance remains a later gate. CU-J.1 is unblocked.


## 2026-12-09 — CU-J.1 Visual Evidence Lifecycle Integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Backend now atomically consumes a bounded, Operation-bound Visual Capture attempt in the existing VisualEvidenceStore for every consented capture result, including unsuccessful native outcomes. A repeated attempt is rejected; ownership binds Operation/approval/Request/Conversation/digest/application; claims expire within the Operation deadline (maximum 900 seconds) and are released with request/operation cleanup. The existing PNG evidence limits, separate API Vision processing consent, AX/Visual lifecycle and AX-only production Provider Tool boundary are unchanged. No parallel capture service, image store or Tool transport was created.

Regression tests were added for failed-attempt consumption, duplicate rejection, cleanup/reclaim and repeated API observation. Source commits: a488aeeb420c80daf7fb9dd6fefef64e7671cb44, 48e80bf0297d50ce44a5f139da6bae1dbea9f468, 33e891ab36f21fa24c8623f32a197d8a68fe7ada. Test commits: e114b499ff436cdd3a50a9e6dd0f8825fadfeec2, a4a0b287c95b120ebd0619625e46cead4af9e66a. Developer-local pytest/Ruff/compileall/diff-check remain pending; no PASS is claimed. Live macOS TCC/ScreenCaptureKit/Provider Vision acceptance remains open. See `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` and `docs/history/VALIDATION_LOG.md`.


**CU-J.1 final source hardening:** the canonical VisualEvidenceStore itself requires the exact matching one-shot capture claim before accepting PNG bytes and atomically consumes the upload allowance under its lock. Regression coverage rejects uploads without a claim. Additional source commit: `1791e54d8fbef47e6e0da638a32a4fa69c73f216`; regression commits: `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. Focused local pytest/Ruff/compileall/diff-check are still pending.


**CU-J.1 consent boundary hardening:** the observation API validates exact authenticated Desktop consent ownership, approved proposal digest, application target, one-shot/one-frame mode and strict retention bounds before consuming the Backend capture-attempt claim. Cross-Operation consent is rejected without consuming the legitimate attempt. Source commits: c4967494be02cd77591e96aa4d0ed006fc50250b, 8bf330fa59b87e4ae63f4a4f2b3199ce93f13cdc; regression commits: 0912eda5eecb56f472ef565e8a8d6b7b145ed942, 92027e0190f8eb2e2ebdbbd6b22c5b13c23caf17, 424da28573de9c3af6dbb766b7065a1e13501b99. Local validation remains pending.


**CU-J.1 validation follow-up (2026-12-10):** local focused pytest evidence: 46 passed, 15 subtests passed, one non-blocking AnyIO deprecation warning; targeted compileall reported no diagnostics. One Ruff I001 import-spacing finding was corrected in `backend/api/computer_use_approvals.py`, source commit `577a1b10d46f2f49613b6b051609c4a8a5cfc491`. The reported trailing whitespace in `docs/history/VALIDATION_LOG.md` is absent from the current main version. Post-correction local validation remains pending; the pre-correction test PASS is not promoted to the corrected HEAD.
 
## 2026-12-10 — VG-02.A Model-Agnostic Execution Contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A typed Backend execution-contract foundation has been added for model-neutral video drivers. It defines canonical model identity/revision/architecture/task/format/fingerprint, resolved local artifact references, bounded engine-neutral request parameters, exact Runtime/host binding, bounded media results, explicit driver registration, one-shot dispatch, deadline/cancellation propagation and exact response provenance. The existing Wan 2.2/stable-diffusion.cpp production route is intentionally not migrated or widened by this contract-only batch. Diffusers/CogVideoX, ComfyUI video, Metal, ANE and new model/host routes remain disabled unless separately qualified. Normative contract: docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md. Task plan: docs/roadmap/VG-02A_MODEL_AGNOSTIC_EXECUTION.md. Local Ruff, focused unittest, compileall and root diff-check are pending; no PASS is claimed.


## 2026-12-10 — CU-J.2 Desktop validation follow-up (POST-FORMAT RERUN PENDING)

Developer-local full Flutter suite passed **865 tests**. `flutter analyze` reported **179 info-level findings and no warnings/errors**; the two prior production annotation warnings have cleared. Pub resolved dependencies; 24 newer package versions remain outside current constraints and were not upgraded. The developer supplied the formatter's exact two formatting diffs for `test/computer_use_operation_service_test.dart`; both were applied on `main` in commit `51d6c233530949b47d1817d9738724b7080ae7cb`. Since the reported test/analyzer results predate that formatting-only commit, rerun format check, focused/full tests and analyzer after pulling. CU-J.2 remains partial pending post-commit Desktop validation and macOS OCR runtime/integration acceptance. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — CU-J.2 Desktop validation confirmed

After pulling the formatting and analyzer-warning fixes, the developer reported: formatter check clean (0 changed files), focused Operation Service tests **20/20**, full Flutter suite **865/865**, and `flutter analyze` with **179 info-level findings, zero warnings and zero errors**. Pub resolved successfully; 24 newer package versions remain incompatible with current constraints and were not upgraded. Desktop test/analyzer validation is accepted for the reported checkout. CU-J.2 remains **partial** until macOS local OCR runtime smoke testing and end-to-end integration acceptance are completed. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — CU-J.2 one-shot OCR attempt hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The local OCR consent, per-Operation API route and Desktop projection into the same local Ollama model are implemented. The latest hardening consumes exactly one OCR attempt on the canonical VisualEvidenceStore entry before reading evidence bytes or invoking Apple Vision; the claim is owner-bound, atomic under concurrent requests, remains consumed on failure and inherits evidence expiry/cleanup. Duplicate calls fail closed without launching another helper. Source and regression commits are recorded in `docs/history/VALIDATION_LOG.md`; the normative lifecycle is in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` §7.5. Developer-local Backend pytest/Ruff/compileall must be rerun after these changes. Desktop validation remains PASS as previously reported (865 tests; analyzer has 179 info findings, zero warnings/errors; format check clean). macOS OCR runtime smoke and end-to-end integration acceptance remain pending, so CU-J.2 is still partial.

## 2026-12-10 — CU-J.2 Desktop OCR response validation (SOURCE COMMITTED; LOCAL RERUN PENDING)

The Desktop Operation API client now rejects malformed local OCR responses before projection into target-resolution reasoning. It validates the 32 KiB text budget, line count/length, exact joined text, confidence and normalized geometry in addition to schema/trust/status. Focused Flutter test, format, analyzer and full-suite reruns are pending for this newest Dart change. The earlier 865-test/analyzer/format evidence predates it. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — CU-J.2 OCR projection budget alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now includes newline separators when enforcing the 32 KiB final OCR text budget, matching Desktop's exact joined-line projection validator. A regression covers the near-limit 256-line case. Backend focused pytest/Ruff/compileall remain pending after this change. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-10 — VG-02 Desktop preflight dialog local validation checkpoint

Developer-reported macOS results on pulled revision `29c85d3e079ee961693044de6e747ac1ec8f2ab5`: preflight dialog Widget tests passed (5 tests), native inference service tests passed (141 tests), and `flutter analyze` completed with 179 info-level findings and no warning/error-severity findings. Eight deprecated DropdownButtonFormField `value` infos occur in the preflight dialog. Conversation timeline test, formatter check and full Desktop suite remain pending; this is not full Desktop validation.
## 2026-12-10 — VG-02.8 Backend validation correction checkpoint (SOURCE CORRECTED; LOCAL RERUN PENDING)

The first developer-local Backend run installed the pinned imageio-ffmpeg 0.8.1 dependency successfully, then reported 63 passing tests, one H.264 transcoder smoke error, one Wan progress assertion failure, and four Ruff findings. The H.264 probe parser now accepts FFmpeg's High 4:2:0 profile annotation while still enforcing 8-bit yuv420p; binary hashing now runs off the asyncio event loop; progress percentage rounding uses deterministic half-up integer arithmetic; and the Ruff import-order/context findings were corrected. These are source corrections only. Focused Backend tests, Ruff, compileall, repository diff-check, Flutter tests/analyzer, and the macOS packaged-runtime gate must be rerun/accepted before closure. See the VG-02.8 entry in docs/history/VALIDATION_LOG.md.

## 2026-12-10 — VG-02 Desktop video progress semantics test failure

The developer-local conversation timeline widget test failed because its semantics-label finder was run without enabling the semantics owner. The test-only correction now calls `tester.ensureSemantics()` and disposes the handle at teardown; committed as `e9bce27eeda97ef07cbd8c2a9f41cc8c97764b48`. Focused rerun remains pending. The formatter check reported six files needing formatting and is not clean. No PASS is claimed. The full changelog history was restored after an accidental truncation.

## 2026-12-11 — Desktop Local AI Setup compatibility handoff removal

Removed the Managed Runtime compatibility and managed-runtime inference UI from System & Inference Engines, along with automatic model-scoped compatibility calls from Desktop download/import navigation. Downloaded Models Install engine now routes exact resolved engine IDs through the existing focus, targeted-scroll and orange-highlight path. Unresolved mappings fail closed rather than guessing. Standalone Bundled engine install/review workflows are preserved. Source commits: `96ec68f4a1e46725952f7af2dc5b440eb349e090`, `cf9683bd83f4724d980731826ba19e1b586281a5`, `ecd8a120d4d6ed6f84e733073a69d462c951cba1`, `0996b20b14b42e226da941dc22ab0a82f565ef79`, `57edc211fcdedda3ae23fad4effc9aa3ea03e4a5`. Local Flutter validation is pending; no PASS is claimed.


## 2026-12-11 — Downloaded-model engine resolution fallback

Desktop's Downloaded Models engine resolver now consumes nested inspection and source metadata even when the backend reports required_engine_id: null. It prioritizes explicit runtime IDs, supports unique format mappings, and keeps ambiguous GGUF fail-closed without guessing. Regression tests cover nested task/architecture, Wan GGUF, bare GGUF and Whisper. Source commits: aac63fb0877753345c3e2808458ddd568d4ac7bd, 24d055b5ac440bcc2197ab9f104064555223e251, 1055ba43f3fb5e4b638c0ba19509ce18e6117071, 599fd4bf2fc519d1e717f8c12d64c9ecd2660717, f3513ef33851de6b29036b5bef63ef056f44d145. Local validation is pending; no PASS claimed. Details: docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md.


Additional regression commit: cb371b5fca846f404ead0f0d5df294d9a28fcb71 adds a positive GGUF family-name resolution case for a Llama repository identity.


Additional fail-closed regression: 7dd679b4460efee13bf3700693177f5ea3468ce9 prevents unsupported diffusion GGUF families (including Flux/SDXL/Qwen-Image) from falling through to llama.cpp; f55f4fe517ad017c75d045e0826b66755a9174a9 covers that behavior in the catalog tests.


### 2026-12-11 — Engine resolution is Backend-authoritative

Downloaded Models engine selection now comes from the Backend's engine_resolution (stable reason_code, message, evidence), with Desktop heuristics kept only for older Backends. Details: docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md. Commit: 35d127abef786f958f4e5a54f29517a36180fed0.


### 2026-12-11 — Silent online engine fallback

Install engine retries unresolved Hugging Face-sourced models via POST /models/engine-resolution/online (Backend-owned identity, pinned metadata, base-model fallback, advisory only, no UI change). See docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md. Commit: f260a081a9525d324871f42333d9f94fcacc0533.


### 2026-12-11 — Universal video model-family Driver architecture registered

ADR-144 and the normative contract `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md` define family-neutral video model resolution and separately qualified application-owned Drivers. The complete implementation plan is UVG-01 through UVG-13: `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`. Architecture decision: `docs/architecture/ADR-144-universal-video-model-family-drivers.md`. Batch A includes the canonical package/capability source contract and focused tests; its source-contract validation is accepted. No production route or new family support is enabled. Existing Wan-specific Provider gating and incomplete production integration remain open implementation gaps.

## 2026-12-11 — UVG-03 focused Driver registry validation PASS (COMPOSITION OPEN)

Developer-local macOS validation on source HEAD `2cf1121af137112ac90bffe63bab61897b9a936d` passed: 24 focused Backend unittests, targeted Ruff, targeted compileall and repository diff-check. The Driver declaration/registry/observability source slice is validated. UVG-03/Batch B is not complete because explicit Backend composition registration is absent. This does not accept production Driver composition or route migration, enable new model families, or close ADR-144/UVG overall acceptance. Evidence is recorded in `docs/history/VALIDATION_LOG.md`; implementation contract: `docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md`.



## 2026-12-11 — CU-J trusted observation authorization regression local validation checkpoint

The developer pulled `origin/main` to `b5150fa93dcaf25d8d8d4ab303130296419fb389` and reported: 12/12 focused Backend unittests passing; targeted Ruff passing; targeted compileall and repository diff-check completing without diagnostics. This closes the focused trusted-tool authorization regression validation gate. It does not close the end-to-end Desktop Computer Use/OCR/provider-inference gate. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-12 — ADR-146 ComfyUI ecosystem integration requirement (ARCHITECTURE BASELINE; IMPLEMENTATION PENDING)

The ComfyUI product requirement is a general local workflow integration for compatible image and video models, including workflows requiring admitted Custom Nodes. ADR-146 and `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` define the architecture: exact ComfyUI build/API lifecycle, capability inventory, typed workflow compiler, immutable/reviewed node package provenance, explicit-consent isolated extension installation, image/video dispatch and output provenance. The prior UVG-08 blocked decision remains accurate for the existing code but is superseded as the forward direction. Current ComfyUI execution remains T2I-only; no video Driver or Custom Node installation path has been implemented. Next: source/installability audit and bounded implementation batches. No local validation or model-backed acceptance is claimed by this documentation-only architecture step.


### ComfyUI upstream interface audit follow-up (2026-12-12)

The COMFYUI-01 contract now records the upstream prompt/queue/history/object-info/system-stats/interrupt/WebSocket API surfaces and the supported custom-node whitelist startup flags. It also records that whitelisted nodes may execute `prestartup_script.py` before normal registration, so such packages are blocked by default pending separate exact-script review. This remains source research and architecture only; no ComfyUI API client, extension installer or image/video Driver has been implemented or locally validated.


### ADR-146 implementation increment 1 — read-only ComfyUI API discovery (2026-12-12)

Source now contains `backend/agent/inference/comfyui_api_client.py` and focused regression tests. The client is read-only, numeric-loopback-only, fixed-route, redirect-disabled and response/concurrency-bounded; it projects `/object_info` into immutable node metadata that is not execution authorization. No process lifecycle, workflow compiler/submission, Custom Node installation, Driver registration or Chat integration is implemented. Existing ComfyUI remains T2I-only and video remains unavailable. Developer-local validation has not been reported; see the Validation Log and UVG-01 roadmap.


### ADR-146 implementation increment 2 — typed ComfyUI workflow compiler (2026-12-12)

The source now includes a typed workflow compiler and focused regression tests. It compares live node socket schemas against separate application-owned admission records, validates image/video task declarations, graph links/types/cycles/outputs/resource bounds, and fingerprints canonical graphs with exact package fingerprints. Path-bearing inputs require opaque managed references resolved by a trusted MYAGENT artifact inventory; raw paths and URL-like literals are rejected. This component does not submit workflows or execute models and is not yet wired to trusted extension admission, artifact resolution, workflow catalog, ComfyUI process lifecycle, Driver registration or Chat. Existing ComfyUI remains T2I-only and video remains unavailable. Developer-local validation is pending; see COMFYUI-01, UVG-01 and Validation Log.


Compiler scope clarification: current node admission binds socket names/types, output types and output-node status and type-checks scalar inputs. It does not yet bind all per-socket configuration metadata such as numeric bounds/defaults/full COMBO options. Any future prompt submission must retain ComfyUI server validation as a mandatory gate and keep nodes with unpinned constraints unavailable. The compiler remains source-only and does not execute workflows.


### ADR-146 implementation increment 3 — managed artifact resolver (SOURCE COMMITTED; VALIDATION PENDING)

The ComfyUI compiler no longer accepts arbitrary managed-reference dictionaries. New `comfyui_artifact_resolver.py` consumes exact records from a future trusted MYAGENT inventory and verifies file-backed model/input/mask/video references beneath fixed ComfyUI namespaces using no-follow directory/file-descriptor traversal, regular-file checks, exact size and SHA-256. Model categories are initially allowlisted. Output prefixes are restricted to a safe single filename component and an empty request-owned output directory. The immutable typed result carries an artifact fingerprint now included in the canonical workflow fingerprint.

Focused filesystem/compiler regressions are committed; developer-local ComfyUI unittest/Ruff/compileall/diff-check evidence is pending. This does not implement the trusted inventory authority, ComfyUI process lifecycle/isolation, Custom Node admission/installation, workflow catalog/submission, output retrieval or image/video Driver. Legacy ComfyUI T2I remains the only existing ComfyUI execution path; no general image/video support is claimed.


Managed artifact hard-link hardening: ComfyUI file-backed references now require `st_nlink == 1` and recheck link count after hashing; focused regression source is committed in `1f201cc29c118b91109a3578c733839e8c9c3215`. Developer-local validation remains pending.


ComfyUI hard-link regression fixture follow-up: added the required `os` import for the `os.link` test setup. Source/test commit: `5be32a9849d2ea3222d4202c2d97bdf8eaec70f1`. Local validation remains pending.


ComfyUI ADR-146 increment 8 local validation (2026-12-12): revision `e561e6ead7c8399bfa78b86da35a98c293edc857` was pulled fast-forward and validated by the developer. Focused ComfyUI suite: 92 tests passed; Ruff: all checks passed; compileall and repository-root diff-check: no diagnostics. The identity binding is not consent, install, activation, isolation or execution. Existing UMRP lifecycle authorities and a separately accepted macOS helper/XPC boundary remain mandatory before any package installation or Custom Node execution. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

### Batch F ComfyUI node-package local validation checkpoint (2026-12-12)

Developer-reported focused ComfyUI unittest suite: 122 passed; targeted compileall: no diagnostics. The same run found one Ruff import-order issue and two trailing-whitespace lines; source/documentation corrections are committed separately. Post-correction Ruff, unittest and diff-check rerun is pending. This does not enable Custom Node execution, Helper/XPC isolation, public operation API integration or production image/video model-family Drivers.

### Batch F ComfyUI package acquisition local validation accepted (2026-12-12)

Developer-local macOS evidence on `56b83a6fe60d67bf57373846543ab105108912b5`: 122 focused ComfyUI unittests passed; targeted Ruff passed; targeted compileall and root diff-check completed without diagnostics. This is focused validation only. Next implementation remains within Batch F / ADR-144 and must integrate the package lifecycle with existing Runtime consent/operation authorities before any Custom Node execution. Production image/video model-family support remains unclaimed.

### Batch F ComfyUI UMRP API/operation integration (2026-12-12)

Backend now exposes a strict node-package review API that accepts only a Runtime version and root IDs from a release-owned ComfyUI node catalog. The exact signed Runtime candidate and recursive node closure are joined into the existing UMRP consent identity; typed context remains server-side and is re-resolved before approval. Approved acquisition is dispatched through the existing durable Runtime operation manager and existing one-use decision store. The app has a pre-startup catalog registration hook but intentionally registers no production node records by default, so the route is unavailable/fail-closed until a trusted catalog is supplied. No Custom Node code is executed; Helper/XPC isolation and production image/video Drivers remain incomplete. Local validation of this increment is pending.


### Follow-up correction — supervisor ownership recovery and lint

The first developer-local validation exposed a fake-host regression: the fixture kept its ownership flag false after a replacement launch, causing the supervisor to correctly fail closed on the new process. The fixture now models a successful new launch by restoring ownership. The supervisor now treats expected native-host transport/runtime errors during ownership checks as loss of ownership, without broad bare exception catches. The filesystem-scope fingerprint also includes the exact executable path. Re-run of the focused tests/Ruff/compileall/diff-check is pending; no PASS is claimed.


### Batch F ComfyUI process-supervisor local validation PASS (2026-12-12)

Developer-reported macOS validation on source HEAD `2d44c56279bb3eb05c58671dd3c9f235bc207f58`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **139 tests passed**; targeted Ruff for the supervisor and its tests — **All checks passed**; targeted compileall — no diagnostics. This accepts only the Backend supervisor/fake-host orchestration slice. The latest report did not include root diff-check. Native macOS Helper/XPC and OS isolation, real process attestation, trusted production catalogs, and image/video Drivers remain unimplemented; no Custom Node execution or production image/video support is enabled.

Source commit: `560fddf3c048cf139f3cf15f78ddd91c8b747e48`. Local macOS validation remains pending.


### Follow-up test-fixture correction — ComfyUI video inspection

Corrected the MP4/WebM test fixture byte escapes in `backend/tests/test_comfyui_workflow_execution.py` so the synthetic media contains actual binary signatures and box payload bytes rather than literal backslash sequences. Test source correction commit: `6886f9c7917cb958e8bc8c701418f5caa54098a4`. This is a fixture-only correction; local test execution remains pending and no validation PASS is claimed.


### Batch F ComfyUI video-inspection validation and lint correction (2026-12-12)

Developer-reported validation on source HEAD `3372d122d4f329cb4bdc785632b53e59c6c7fb41`: 141 focused ComfyUI tests passed; targeted compileall and repository-root diff-check completed without diagnostics. Ruff identified two import-formatting findings, now corrected in a follow-up source commit; post-correction lint and regression rerun remain pending. The working-tree runtime data/artifacts were preserved and excluded. Video output inspection remains an output-contract increment only; `VIDEO_DRIVER_NOT_REGISTERED` remains the blocked readiness state and no production Driver or Custom Node execution is enabled.


### Batch F ComfyUI video-inspection validation accepted (2026-12-12)

Developer-reported local validation on e7cfad9fbca423271efc5a7e07a710f21f137fdd: 141 focused ComfyUI tests passed; targeted Ruff reported All checks passed; targeted compileall and repository-root diff-check completed without diagnostics. This evidence accepts the workflow-boundary common video inspection integration only. The next output-evidence consistency hardening increment is source committed separately and remains pending local validation; no ComfyUI production Driver or Custom Node execution is enabled.


### Batch F ComfyUI video-inspection evidence consistency (2026-12-12)

Source commit c4731c80aff6f86e9de9246a29f60f1217df9bf7 tightens the output evidence boundary: MP4 metadata-only and AVI decoded-frame claims must match their exact supported profiles; container/media/extension/codec combinations and frame-count/timing values are checked. Focused regressions are committed. Developer-local validation is pending; UVG-08 remains blocked with VIDEO_DRIVER_NOT_REGISTERED.


### Batch F ComfyUI video-inspection evidence consistency — validation PASS (2026-12-12)

Developer-reported local validation on main 7d7bc2b5b5bd8797010919814c563ef8e398c181: 144/144 focused ComfyUI tests passed, Ruff passed, compileall clean, and root diff-check clean. This supersedes the pending status for commit c4731c80aff6f86e9de9246a29f60f1217df9bf7. No production ComfyUI Driver or Custom Node execution is enabled; VIDEO_DRIVER_NOT_REGISTERED remains unchanged.

## 2026-12-12 — Batch F ComfyUI native-host network-isolation blocker

The dedicated `ComfyUIHostService.xpc` remains a fail-closed IPC scaffold. Source review confirms its only explicit entitlement is App Sandbox and its lifecycle methods reject launch/cancel/stop. Apple's network client/server entitlements permit outgoing/incoming connection initiation; for TCP they do not constrain data flow or provide a loopback-only egress policy. Therefore adding these entitlements would not prove hostile Custom Node code cannot reach external hosts. The next gate is a supported macOS isolation architecture proof that preserves the required local control channel while denying direct TCP/UDP/DNS and subprocess egress, plus exact filesystem confinement, process-incarnation attestation, cancellation and orphan cleanup. No host launch, Custom Node execution or Driver is enabled; ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`. Normative details: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11.

## 2026-12-12 — Batch F macOS network isolation architecture spike

Research compared a Network Extension Content Filter with a private AF_UNIX API hosted by a child inheriting the dedicated ComfyUI XPC service sandbox. macOS content filters are System Extensions and product-build NEFilterManager configurations are restricted to supervised devices, so this is not the default consumer baseline. The inherited-sandbox/AF_UNIX design is only a candidate: AF_UNIX permission, direct TCP/UDP/DNS denial, subprocess inheritance, ComfyUI's aiohttp UnixSite integration and exact filesystem/bookmark scope remain unproven. Next increment: a test-only signed-Release proof harness with no production launch API. The native host remains fail-closed; no Custom Node or ComfyUI image/video Driver is enabled; `VIDEO_DRIVER_NOT_REGISTERED` remains. Normative details: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.12.


## 2026-12-12 — Batch F ComfyUI test-only isolation proof harness boundary

Inspected the current XPC service/client/protocol, App Sandbox entitlements, Xcode project target wiring and existing XCTest coverage at main `5f901017638911af4f183329039200d67377dfcc`. Existing tests exercise fail-closed protocol values, not a spawned child under the signed Release service sandbox. The next source slice is therefore restricted to a test-only fixture running under the exact production XPC sandbox profile, with a fixed AF_UNIX positive control; active IPv4/IPv6 TCP, UDP/DNS/raw-socket negative controls; child/grandchild and inherited-descriptor probes; exact filesystem/bookmark adversarial checks; and cancellation/orphan cleanup. Ambiguous timeout/refusal/wrapper errors are inconclusive. The fixture must not add a production launch API or change capabilities. If Xcode cannot exercise the real production profile without duplicating or weakening the boundary, stop and retain fail-closed behavior. Normative matrix: protocol §11.12.

This is a documentation/inspection increment only. No source, entitlement, Xcode target or test code changed; no local macOS/Xcode or signed Release probe was run. ComfyUI host launch remains disabled, Custom Nodes remain unavailable, and video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Batch F ComfyUI isolation evidence evaluator

At `main` `206b10bcb36f44bbd1b505355a2a85ec74b62bdd`, added a test-target-only pure Swift evidence evaluator and focused XCTest class to `desktop/macos/RunnerTests/RunnerTests.swift`. It pins service/child signing identities, requires Release/no-network/no-App-Group sandbox metadata, complete unique probe coverage, AF_UNIX and approved filesystem positive controls, direct EPERM/EACCES denials for prohibited network/filesystem operations, and an explicit inherited-descriptor policy result. Tests cover ambiguous timeouts/refusals/unsupported outcomes, wrong errno, missing/duplicate probes, identity drift and entitlement drift.

This increment is only an evidence acceptance model. It does not spawn the child, perform any syscall, inspect the actual signed entitlements, or qualify AF_UNIX/network/filesystem isolation. No local Xcode build or XCTest was run. A test-only path executing inside the actual signed Release XPC service sandbox remains unimplemented. Production XPC capabilities remain fail-closed, Custom Nodes remain disabled, and video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Isolation evidence classifier hardening

Follow-up source review tightened the test-only evidence evaluator: an EPERM/EACCES result is accepted only when the observation separately records a sandbox violation, and network client/server entitlements are independently checked for service and child. This is still only an evidence-shape evaluator; no syscall/audit capture, Xcode test or signed Release sandbox experiment has been run.

### Batch F ComfyUI isolation evidence evaluator — local XCTest validation (2026-12-12)

Developer-reported local Xcode test run on source HEAD `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. The RunnerTests suite passed, including the ComfyUI fail-closed protocol/capability regressions, and all seven ComfyUIIsolationEvidenceTests passed. The tests validate complete evidence shape, explicit sandbox-violation attribution for EPERM/EACCES, positive controls, descriptor-audit policy, identity/entitlement drift and rejection of ambiguous outcomes. Build-phase notes stating that scripts run on every build are informational; the test session still completed successfully.

This evidence accepts only the pure test-target evidence evaluator and existing XPC contract tests. It does not prove a signed Release XPC launch, child-process sandbox inheritance, AF_UNIX communication, direct TCP/UDP/DNS/raw-socket denial, filesystem/bookmark confinement, inherited-descriptor policy or lifecycle cleanup. No production host capability is qualified; XPC launch/cancel/stop remain fail-closed, Custom Node execution remains disabled and ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`. The next gate remains the actual signed-Release test-only proof fixture in protocol §11.12.

### Batch F ComfyUI isolation harness execution-path blocker (2026-12-12)

Source inspection of the shared Runner scheme, RunnerTests host configuration, ComfyUIHostService target and its XPC source shows that the current Xcode TestAction selects Debug and runs hosted tests inside the Runner application. The ComfyUI XPC service has no test-only probe entry point; its only lifecycle methods remain fail-closed. The existing evidence evaluator validates synthetic evidence shape only and cannot execute syscalls in the actual signed Release service sandbox.

No fake probe harness, generally callable production diagnostic API, or copied unverified entitlement profile was added. This increment changes documentation only; no Xcode build or OS sandbox probe was run. Before implementing the syscall matrix, an auditable mechanism must be established to execute fixed probes under the exact production signed Release service sandbox without expanding the production API or weakening/duplicating its boundary. Host capabilities remain false, Custom Node execution remains disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-12 — Batch F same-target Release XPC isolation-harness design resolution (DESIGN ONLY)

The Xcode execution-path blocker now has a candidate resolution documented in protocol §11.12.3: reuse the existing ComfyUIHostService target in its actual Release configuration and production entitlement file, compile a fixed probe-only XPC method exclusively into a dedicated test invocation, and have RunnerTests orchestrate the launchd-managed connection while probes execute in the XPC service process. Compare the test service's signed effective entitlements, Team/bundle identity, designated requirement, XPC metadata and relevant build settings against a separately built production Release archive. The test executable differs from production and is never shippable; only sandbox-profile and identity equivalence are claimed.

This is a design/documentation increment only. No source, Xcode scheme, build setting, entitlement or test changed; no local Xcode build, signed service launch or OS isolation probe was run. AF_UNIX, network denial, filesystem/bookmark scope, child inheritance and lifecycle cleanup remain unproven. Production host capabilities remain fail-closed, Custom Nodes remain disabled, and ComfyUI video remains unavailable with VIDEO_DRIVER_NOT_REGISTERED.


## 2026-12-12 — Batch F first same-target Release XPC probe source slice (LOCAL VALIDATION PENDING)

Added a compile-time-only `COMFYUI_ISOLATION_PROBE` XPC method to the existing ComfyUIHostService target and its Runner client. The dedicated `ComfyUIIsolationTests` scheme selects Release; the method reports its own PID and signed identifier/Team ID and executes a fixed AF_UNIX socketpair positive control inside the XPC service process. Added a macOS orchestration script that runs the test variant, builds a separate normal production Release archive without the probe condition, compares signed entitlements/designated requirement/signing identity/XPC Info.plist identity and type, and checks that the production service executable does not contain the test selector.

This is only an XPC identity and AF_UNIX smoke probe. It does not authenticate the PID against an external audit token or prove sandbox-attributed denials, TCP/UDP/DNS/raw-socket egress denial, exact filesystem/bookmark scope, child/grandchild inheritance, inherited-descriptor policy or lifecycle cleanup. No local macOS Xcode build, service launch, XCTest or codesign/archive comparison was run. All production host capabilities remain false, Custom Node execution remains disabled and ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Batch F Release XPC probe compile failure and correction

The developer ran `./desktop/macos/scripts/run_comfyui_isolation_tests.sh`; the Release ComfyUIHostService compile failed because the Swift SDK expects `SecStaticCode` for `SecCodeCopySigningInformation` while `SecCodeCopySelf` returns `SecCode`. Corrected the test-only probe to call `SecCodeCopyStaticCode`, check the result, and then read signing metadata from the unwrapped static code. The run stopped before XPC launch, XCTest, archive comparison or syscall execution. The source correction is committed, but local rerun remains pending. No host capability or readiness state changes; Custom Nodes remain disabled and ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-13 — Nested XPC Info.plist lookup correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer-reported run passed the Release XCTest action and production archive, and both XPC bundles passed strict signature verification and designated-requirement checks. The orchestration then failed because it converted the nested PlistBuddy key `:XPCService:ServiceType` into the invalid dotted path `:XPCService.ServiceType`. The script now retains PlistBuddy's colon-delimited nested path and emits a metadata-comparison PASS only after the test and production bundle values match. A fresh local run is still required to validate entitlement, designated-requirement, identity and Team ID comparisons. Host isolation remains unqualified and all capability gates remain fail-closed.


## 2026-12-13 — Batch F Release XPC peer-PID validation checkpoint (BOUNDED PASS)

Developer-reported `run_comfyui_isolation_tests.sh` completed with **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. Candidate metadata/digest preflight passed; both test and production XPC bundles passed strict signature and designated-requirement checks; Info.plist metadata matched; and the clean probe-enabled Release service matched production signed entitlements and identity metadata. The current test-only probe includes the public `NSXPCConnection.processIdentifier` peer-PID equality assertion and independent Security.framework code-identity validation, plus the AF_UNIX socketpair positive control. The supplied transcript does not include local `git rev-parse HEAD`; do not attribute this validation to an unverified SHA.

This is a bounded XPC identity/AF_UNIX smoke and signed-profile comparison PASS only. It does not prove network denial, filesystem confinement, child/grandchild sandbox inheritance, inherited-descriptor policy, sandbox-denial attribution, audit-token/process-incarnation binding, cancellation/orphan cleanup, model-backed inference, or packaging/notarization readiness. Production ComfyUI host capabilities remain fail-closed; Custom Node execution is disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-13 — Batch F clean Release IPv4 TCP probe implementation (LOCAL VALIDATION PENDING)

The live ComfyUI network probe has been moved out of the XCTest action: a compile-time-only entry point in the probe-enabled Release Runner app now invokes the existing XPC probe after a clean Release rebuild. The service performs one fixed IPv4 loopback TCP connect attempt. The orchestration supplies an active unsandboxed listener positive control, checks that the service does not connect, and requires a unified-log network sandbox denial correlated to the XPC peer PID and Security.framework-verified service identity. This is source-only; local Swift/Xcode execution and sandbox attribution are pending. It does not qualify IPv6, UDP, DNS, raw sockets, child inheritance, filesystem confinement, descriptor policy or lifecycle. Production capabilities remain fail-closed and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


### Batch F — IPv4 TCP sandbox attribution v6 result and correction (2026-12-13)

The developer's v6 run completed Release XCTest and the probe-enabled Release build successfully. The live XPC service reported PID `39450`, matching `NSXPCConnection.processIdentifier`; socket creation returned `0`, TCP connect returned `EPERM`, and the external listener received no service connection. However, no sandbox `network-outbound` denial record correlated to that PID was found. The result is therefore inconclusive and must not be recorded as an App Sandbox denial PASS. The harness source was corrected to query `com.apple.sandbox.reporting` with info/debug records and exact PID correlation, with bounded diagnostic output on failure. This correction awaits a fresh local macOS run. Production ComfyUI host capabilities remain fail-closed; Custom Node execution remains disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## Batch F — ComfyUI IPv4 sandbox attribution checkpoint (2026-12-13)

The v7 clean Release probe passed XCTest and the probe-enabled app build, but did not qualify network isolation. XPC service/peer PID 41767 returned EPERM from IPv4 TCP connect and did not reach the positive-control listener. The only sandbox log event identified myagent-backend PID 41768 and file-read-data; the structured log event processID was 0 (kernel logger). It is not evidence of XPC PID 41767 network-outbound denial. A post-run ps returned no rows and establishes no process lineage.

The harness now captures com.apple.sandbox.reporting both live (log stream) and from the persisted log window, while retaining exact XPC PID plus network-outbound correlation. This source change is committed but not locally validated. No network-isolation PASS is accepted. Keep all ComfyUI host capabilities fail-closed, Custom Node execution disabled, and VIDEO_DRIVER_NOT_REGISTERED unchanged.


## Batch F — transient secure-timestamp signing failure and bounded retry (2026-12-13)

Local v8 failed during managed CPython signing with "The timestamp service is not available". Local v9 passed Release XCTest but failed at the final OfflineRuntimeService.xpc re-seal with "A timestamp was expected but was not found." The individual managed CPython libraries and interpreter had reached their signing steps. A separate copy-only test later succeeded with and without --timestamp using the same Apple Development identity. The evidence is consistent with an intermittent Apple timestamp-authority issue, not a proven certificate defect. Apple Developer Technical Support has documented this exact intermittent timestamp error: https://developer.apple.com/forums/thread/654794.

On main, backend/scripts/sign_managed_cpython_macos.sh now retries only recognized timestamp-service failures up to three total attempts with bounded 2/4-second delays. Release signing still requires secure timestamps; no no-timestamp fallback or signature-verification relaxation was introduced. Source commits: 2983bd2352849e2883ba0de8bdd6badb213429dc and 5fd160e5dc1eb05030d94e6d4c0f10e877ff4ab3. Local validation of this retry change is pending. v9 did not reach the live ComfyUI probe or production Archive comparison; network-isolation evidence remains inconclusive, host capabilities remain fail-closed, Custom Node execution remains disabled and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.

## 2026-12-13 — ADR-144 Batch F universal ComfyUI scope clarification (DOCUMENTATION ONLY)

Commit: `943d730003395768943409d96bd166ad45574c97`.

The ADR now explicitly requires one managed ComfyUI execution engine for compatible image and video model families, with model-specific versioned workflow templates and exact package/Runtime/artifact/output declarations. The earlier UVG-08 blocked decision is historical evidence, not the forward product scope. Trusted Local ComfyUI is the MVP execution posture; OS sandbox qualification may be deferred, but UMRP consent, package provenance, bounded execution, artifact integrity and output validation remain required.

Validation: documentation-only change. No Python tests, Ruff, compileall, macOS build, model inference, Runtime launch or image/video end-to-end acceptance was run. No production Driver or ComfyUI capability is claimed by this commit.


## 2026-12-13 — ComfyUI managed data-root fixture correction

The first local validation of the required comfyui_data_root contract ran 159 focused tests and reported 15 supervisor setup errors. Root cause: the shared fixture created models/input/output after constructing ComfyUIProcessLaunchSpec, while __post_init__ correctly validates those directories immediately. The fixture now creates the managed namespace before construction. Ruff and compileall were clean in the reported run; the focused suite must be rerun before accepting this increment. No process Host, Driver, or image/video inference is enabled by this test-only fix.


## 2026-12-13 — Batch F deterministic ComfyUI launch-plan compiler (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure, immutable launch-plan compiler that translates the exact ComfyUI process specification into a fixed no-shell invocation: verified Python executable and Runtime entrypoint, managed base/input/output paths, loopback-only bind, bounded port, and model-root config. Runtime version/fingerprint, package closure identity, filesystem-scope fingerprint and execution posture are retained in the plan. Custom Node launch remains blocked until UMRP-consented inert package publication has a separately verified activation/materialization path. This compiler does not spawn a process or prove isolation; native XPC Host, API/Driver composition, production templates and model-backed image/video inference remain pending. Local validation is pending.


## 2026-12-13 — Developer-reported ComfyUI supervisor validation PASS

Developer-local rerun after the managed data-root fixture correction reported 159 ComfyUI tests passing, Ruff `All checks passed!`, compileall without diagnostics and root diff-check without diagnostics. This validates the supervisor/data-root increment. The later deterministic launch-plan compiler was committed after this run and remains locally unvalidated; no native Host launch or model-backed image/video inference is implied.


## 2026-12-13 — Atomic ComfyUI model-path config writer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a bounded atomic writer for the compiler-generated ComfyUI extra-model-path configuration. It binds the fixed config destination beneath the managed data root, validates the JSON/YAML-subset payload, verifies managed namespaces without following symlinks, uses an exclusive mode-0600 temporary file relative to an open directory descriptor, and fsyncs/atomically renames. No process launch, Custom Node activation or isolation claim is introduced. Local validation is pending.

Developer-reported 165 ComfyUI tests, Ruff, compileall and diff-check passed immediately before this writer was added. Those results cover the preceding launch-plan/supervisor state only, not the new config writer.


## 2026-12-13 — ComfyUI config writer lint correction

Developer reported 170 focused ComfyUI tests passing, compileall and diff-check clean, but Ruff identified one I001 import-order issue in the new config writer. The source import form has been corrected on main. Full local validation of this correction remains pending.


Follow-up: Ruff I001 persisted after the initial import adjustment. The config writer now uses os.PathLike[str] return annotation and has no pathlib import. Rerun is pending.

## 2026-12-13 — Batch F ComfyUI config materialization validated locally

The developer reported a successful focused local validation of the atomic ComfyUI model-path config writer: Ruff passed, all 170 focused ComfyUI tests passed, and targeted compileall completed without diagnostics. This closes the previous local-validation-pending note for the config writer only. It does not establish a running ComfyUI process, model-backed image/video generation, OS isolation qualification or production Driver readiness. See protocol §11.19 and `docs/history/VALIDATION_LOG.md` for the bounded evidence.


## 2026-12-13 — Batch F ComfyUI XPC launch-plan wire contract

Added a schema-v2 Backend-to-native-Host request encoder and matching Swift DTO validation. The request binds the immutable compiled process plan and its optional generated model-path config under a 128 KiB wire limit. This is transport groundwork only: the native service still rejects launch, and no ComfyUI Runtime process, image/video inference or Driver readiness is claimed. See protocol §11.20 and ADR-144.

## 2026-12-13 — Batch F Swift schema-v2 XCTest fixture correction

The macOS build exposed stale RunnerTests initializers after ComfyUIHostLaunchRequest moved to schema v2. The test now supplies the full immutable launch-plan DTO and asserts endpoint/argv port consistency. The prior 174-test Backend validation remains valid; Swift/Xcode validation is pending. No process Host lifecycle or ComfyUI execution is enabled.


## 2026-12-13 — Batch F schema-v2 native XPC validation checkpoint

Developer-reported Xcode test action: **TEST SUCCEEDED** for the listed RunnerTests and ComfyUIIsolationEvidenceTests. This validates the Swift request DTO and current fail-closed behavior only; no ComfyUI process launch, Trusted Local capability, image/video inference or Driver readiness is implied. Next implementation target is the explicitly non-sandbox-claiming Trusted Local process lifecycle.


## 2026-12-13 — Batch F Trusted Local capability contract

The ComfyUI Host capability DTO now uses schema v2 to distinguish strict sandboxed launch from Trusted Local support without weakening the strict evidence gate. Current native service remains fail-closed for both modes. See ADR-144 and ComfyUI protocol §11.22.


## 2026-12-13 — ComfyUI fail-closed schema correction

Fixed the stale schema-v1 value in `ComfyUIHostCapabilities.failClosed`; it now emits schema v2 while all execution and helper capability flags remain false. User-reported failing XCTest is awaiting local rerun.


### Batch F validation update — 2026-12-13

Developer-reported macOS Xcode test action completed with **TEST SUCCEEDED** after the `ComfyUIHostCapabilities.failClosed` schema correction. RunnerTests and all seven ComfyUIIsolationEvidenceTests passed. This accepts the schema-v2 fail-closed DTO and test-evaluator regression slice only; native ComfyUI launch remains disabled, Trusted Local capability is not advertised, and model-backed image/video execution is not validated.

## 2026-12-13 — ADR-144 universal ComfyUI video Driver bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added one application-owned `ComfyUIVideoDriver` adapter for the existing `VideoGenerationExecutionRegistry`. Its descriptor uses explicit wildcard matching for model architecture, artifact format, workflow mode, managed artifact roles and scalar parameter names; task and host target remain constrained. The adapter starts through an injected ComfyUI supervisor readiness callback, resolves model/artifact records through an app-owned inventory callback, and delegates family compatibility to `ComfyUIWorkflowExecutionService.execute_compatible()`. The existing versioned template catalog, package-closure verifier, live node inventory, managed-artifact resolver, typed compiler, bounded execution API and video-output inspector remain the authorities.

The adapter accepts exactly one inspected video output because the current `VideoExecutionResult` contract is single-payload. It binds output metadata, workflow/catalog/package fingerprints, Driver ID, host target, model identity and artifact fingerprint into the returned result. No model-family name allowlist or caller workflow JSON was added.

This is the reusable Driver implementation slice, not a claim that every ComfyUI model is inherently compatible. A model becomes executable only when a reviewed versioned template, required node-package closure, managed artifact records and a functioning ComfyUI Host are present. The current native XPC Host still advertises no launch capability and production template catalogs remain unpopulated; production registration and model-backed qualification remain pending. Developer-local tests, Ruff, compileall and root diff-check are pending.


## 2026-12-13 — ADR-144 Driver composition Python validation accepted

Developer-reported local evidence now closes the Backend Driver-composition validation slice: 187 ComfyUI tests passed, including the 5 composition, 8 universal Driver and 15 process-supervisor focused tests; the targeted Ruff rerun reports **All checks passed!** Targeted compileall and repository-root diff-check previously reported no diagnostics. This does not qualify or enable the native XPC process lifecycle, Trusted Local/sandboxed execution, production catalogs or model-backed inference. The next bounded implementation remains the native Host lifecycle, which must stay fail-closed until its Runtime trust, executable identity, process-incarnation and cancellation/reaping contracts are implemented and locally qualified. See docs/history/VALIDATION_LOG.md and ADR-144.


## 2026-12-13 — Trusted Local ComfyUI process host implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `ComfyUILocalProcessHost` as a direct local-process implementation for the explicit `trusted_local` posture. It starts the configured ComfyUI Python executable with the compiled fixed argv, waits for `/system_stats`, tracks the child process handle and process-incarnation token, and supports terminate/kill/reap. Its capability report explicitly states that no OS sandbox, network-egress restriction, filesystem-scope enforcement, or Custom Node support is provided. It does not enable sandboxed mode or Custom Nodes. This is an ordinary local user process and is not an isolation boundary. The app still needs release configuration to construct the Runtime launch spec, workflow catalog and execution service before the universal Driver can be registered. Developer-local tests and Ruff are pending.
