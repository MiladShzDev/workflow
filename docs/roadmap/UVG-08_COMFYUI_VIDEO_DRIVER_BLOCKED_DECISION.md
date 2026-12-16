> **Status update (2026-12-13): HISTORICAL BLOCKED-DECISION RECORD; FORWARD SCOPE SUPERSEDED.** This document preserves the exact evidence and security analysis for the earlier UVG-08 decision. It no longer defines Batch F product scope. ADR-144 now requires one managed ComfyUI engine for all compatible image and video model families, with model-specific reviewed workflow templates and package/runtime contracts. The MVP may use Trusted Local ComfyUI and defer OS sandbox qualification, while retaining UMRP consent, package provenance, bounded execution, artifact integrity and output validation. Do not use the historical “do not register ComfyUI video” statements below as the forward implementation direction; they describe the earlier blocked state. Individual model combinations remain not-ready until their exact gates pass.

---

## ADR-146 implementation increment 5 — node admission and workflow template catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added immutable application-owned catalog domain models in `backend/agent/inference/comfyui_catalog.py`. Node package records bind immutable source revision, license/provenance, exact file inventory, pinned dependency fingerprints, declared capabilities, reviewed node schemas and prestartup-script policy. The catalog resolves the exact package/dependency fingerprint set required by a template and rejects live schema drift. Versioned MYAGENT workflow templates bind exact node/package requirements and parameter sets; their fingerprint is included in the canonical compiled graph fingerprint.

No production node package or workflow template entries are populated. The package fingerprint map is a future verified installed-inventory input; this increment does not verify installed files, install or execute Custom Nodes, establish OS process isolation, or introduce a trust root/consent/installer. The previous revision `136f72400cdbdcb9ea038627cb034b10b37e57e4` passed 49 focused ComfyUI tests, Ruff, targeted compileall and root diff-check. The catalog increment and its 19 focused regressions remain pending developer-local validation; the expected focused ComfyUI suite size is 68 tests.

ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; no Driver is registered.

---

# UVG-08 / Batch F — ComfyUI Video Driver: Blocked Decision

**Date:** 2026-12-12  
**Branch:** `main`  
**Decision status:** **BLOCKED — video capability remains unavailable**  
**Architecture:** ADR-144 — Universal Video Model-Family Driver Architecture  
**Normative contract:** `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`

## Decision

Do not register or advertise a ComfyUI video Driver in this batch. Keep ComfyUI video unavailable with the stable readiness reason `VIDEO_DRIVER_NOT_REGISTERED`.

This is the explicit blocked-decision deliverable permitted by UVG-08. It is not a video implementation, Runtime qualification, or production-support claim. The existing ComfyUI image path remains unchanged.

## Repository evidence

- `backend/agent/inference/comfyui_runtime_adapter.py` is a fixed core-node **text-to-image** adapter. Its executable matrix is only `safetensors + text_to_image`; the broader `declared_tasks` tuple is inventory metadata, not executable support.
- Its `generate()` method deliberately raises `TASK_UNSUPPORTED`; the only executable entrypoint is `generate_image()`.
- The adapter runs a MYAGENT-authored fixed in-process core-node sequence in an isolated child process. It does not call the ComfyUI server/API, accept workflow JSON, or load external custom nodes. Reusing it as a video Driver would therefore be a false capability claim.
- `backend/tests/test_comfyui_runtime_adapter.py` already guards the T2I-only support matrix, generic generation fail-closed behavior, and the absence of caller workflow/custom-node loading.
- The existing immutable source audit selected ComfyUI release `v0.46.4`, upstream commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. That audit is a source-selection record, not a verified video server/API contract or an admitted Runtime. It also records unresolved dependency pinning, complete wheelhouse/SBOM and operational qualification gaps.
- The video execution composition registers only the application-owned Wan and CogVideoX Drivers. No ComfyUI video Driver is registered.

## Exact prerequisites not yet established

1. **Pinned video interface:** a source-audited, immutable ComfyUI build with the exact local API/server contract and workflow schema used for video execution. The existing v0.46.4 source pin does not establish this video contract.
2. **MYAGENT-owned workflow:** one deterministic, versioned video workflow template with a complete node/operation allowlist, exact node classes and version constraints, and explicit input/output schemas. No caller-supplied executable workflow may be accepted.
3. **Video-node provenance:** evidence that every admitted node is an approved ComfyUI core node or an independently reviewed, pinned and managed dependency. Arbitrary custom nodes, dynamic imports, scripts and workflow commands remain prohibited.
4. **Model package contract:** exact model repository/revision, architecture/task/mode, required artifact roles, file set, license/provenance and digest manifest for the first admitted ComfyUI video model. No generic checkpoint or filename-based model inference is sufficient.
5. **Runtime qualification:** a complete immutable dependency closure for the exact host target, signed Runtime manifest/installation record, startup/health/capability probes and exact compute qualification through existing UMRMP authorities. The earlier ComfyUI source audit did not produce an admitted Runtime closure.
6. **Execution boundary:** a reviewed local-only API boundary with loopback-origin enforcement, authentication, request/response bounds, no arbitrary URLs or filesystem paths, no network egress during inference, bounded concurrency, timeout, cancellation and process/task cleanup. The current fixed child-process T2I adapter is not this server/API boundary.
7. **Output contract:** exact video container/codec and metadata rules, bounded output staging, regular-file and approved-root checks, frame/duration/FPS/dimension validation, common output inspection and exact request/model/artifact/Runtime/host provenance.
8. **Adversarial acceptance:** malicious workflow fixtures proving rejection of unapproved nodes, node/version drift, path traversal, symlink escape, external URLs, scripts/custom code, oversized inputs/outputs, malformed media and cancellation/cleanup races.
9. **Operational evidence:** local focused Backend/Ruff/compile validation, followed by an exact model-backed run on the declared host, decoded-frame/visual review and resource/process evidence. None is inferred from source metadata or synthetic fixtures.

## Security and compatibility constraints

- Do not widen `ComfyUIManagedInferenceAdapter.supported_tasks`, `supports()`, or the generic `generate()` path to claim video.
- Do not add ComfyUI to `VideoGenerationExecutionComposition`, Provider candidates, readiness as ready, API dispatch or Chat selection.
- Do not introduce a second Driver registry, Runtime installer, trust root, consent flow, or remote/cloud fallback.
- Preserve the existing ComfyUI T2I path and all Wan/CogVideoX behavior.
- Do not accept arbitrary workflow JSON, custom nodes, scripts, shell commands, URLs, or workflow-controlled paths.

## Re-entry criteria

UVG-08 may be reopened only when prerequisites 1–8 have concrete, reviewable source/contract evidence. Implementation must then add a distinct application-owned ComfyUI video Driver to the existing single registry, exact model/runtime resolution, a fixed MYAGENT-owned workflow and adversarial tests. The Driver must remain unregistered until its descriptor, Runtime, host, artifact and output contracts are validated. Production support additionally requires prerequisite 9.

## Validation record

This batch is a documentation-only blocked decision based on the current repository source and existing source audit. No production code or test was changed, and no local test, Ruff, compileall, Runtime installation, model inference or visual acceptance is claimed. Existing regression source is `backend/tests/test_comfyui_runtime_adapter.py`; it protects the current T2I-only boundary but does not validate video support.



## Superseding product requirement — ADR-146 (2026-12-12)

The blocked decision above records the state and evidence at the end of Batch F. It is now superseded as the **forward implementation direction** by ADR-146: MYAGENT must build a general ComfyUI image/video integration that can support compatible models requiring admitted Custom Nodes. See `docs/03_ARCHITECTURE_DECISIONS.md` and `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`.

This supersession is not an implementation or support claim. The existing ComfyUI path remains T2I-only, and ComfyUI video remains unavailable until the new API, workflow, extension, Runtime, output and acceptance gates pass. The earlier security prerequisites remain valid and are expanded by the new contract.


## ADR-146 implementation progress — read-only API discovery (2026-12-12)

A bounded read-only ComfyUI API client source slice now exists at `backend/agent/inference/comfyui_api_client.py`, with focused tests in `backend/tests/test_comfyui_api_client.py`. It reads local `/object_info`, `/system_stats`, `/queue` and validated prompt history only. It does not start ComfyUI, submit workflows, execute nodes, install extensions or register a video Driver. Therefore the blocked decision remains accurate for executable ComfyUI video support. Developer-reported local validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 focused ComfyUI tests passed; scoped Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. The latest socket-schema increment is not included in that run.


## ADR-146 implementation progress — typed workflow compiler (2026-12-12)

A typed workflow compiler source slice now exists at `backend/agent/inference/comfyui_workflow_compiler.py`, with focused tests in `backend/tests/test_comfyui_workflow_compiler.py`. It validates live node socket schemas against separate application-owned admission records, task compatibility, graph links/types/cycles/output nodes, resource bounds and deterministic package-bound fingerprints. Path-bearing inputs require trusted managed artifact references and lexical safe-relative-path validation.

This compiler is not wired to a trusted node-admission service, artifact resolver, workflow catalog, process/API submission or video Driver. The UVG-08 executable-video blocked status remains accurate. Local validation is pending.


## ADR-146 implementation progress — managed artifact and socket-schema hardening

The typed workflow compiler now consumes the immutable managed-artifact resolver result; the resolver verifies exact trusted records under fixed ComfyUI model/input/output namespaces with descriptor-relative no-follow opens, regular-file checks, size and SHA-256 verification, hard-link rejection and a canonical artifact fingerprint. The latest source increment additionally pins complete bounded required/optional input socket configuration, ordered COMBO options, numeric bounds and step alignment into the admitted schema and workflow fingerprint.

Developer-reported validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea` passed 46 focused ComfyUI tests, scoped Ruff, targeted compileall and root diff-check. The socket-schema increment and its new tests are source-committed after that HEAD and require a new local run.

This remains forward ADR-146 integration work only. It does not satisfy the exact workflow/model/Runtime/process/output prerequisites or register a ComfyUI video Driver. The executable video capability remains blocked with `VIDEO_DRIVER_NOT_REGISTERED`.


## Backend supervisor increment — source committed; native host still blocked

The Backend process lifecycle state machine is now implemented in `backend/agent/inference/comfyui_process_supervisor.py`. It refuses startup unless an injected native host reports signature-verified helper identity, process sandboxing, denied network egress and enforced filesystem scope. It binds the exact Runtime/package-set/filesystem identity and process incarnation, and exposes a synchronous ownership predicate for the execution API. No direct Python subprocess fallback exists.

This does not change the blocked capability decision: there is no production macOS ComfyUI XPC host, no admitted signed ComfyUI Runtime candidate/catalog, no production node/workflow records and no ComfyUI video Driver. Video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. Local validation of the new Backend supervisor tests is pending.


## 2026-12-12 — Batch F ComfyUI common video-output inspection integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model-family-neutral `ComfyUIWorkflowExecutionService` now runs every returned video artifact through the existing `inspect_video_output()` contract before returning a successful workflow result. Inspection runs off the asyncio event loop, sequentially to bound CPU/memory pressure, and the total video-artifact batch is capped at 512 MiB. The immutable result carries typed container, codec, dimensions, frame count, FPS, duration and inspection-depth evidence. Unsupported/malformed formats (including WebM, which the common inspector does not support) fail closed; this does not register a Driver or change `VIDEO_DRIVER_NOT_REGISTERED`.

Source commit: `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`. Added focused regressions for valid MP4 inspection and rejection of unsupported WebM. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. This increment does not establish a ComfyUI Runtime, process host, production workflow/template catalog, model-backed video generation or visual-quality acceptance.


## Batch F — video inspection evidence consistency increment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ComfyUIVideoOutputInspection now enforces coherent container/media/extension/codec combinations and ties inspection depth to the real parser capability: MP4 is metadata/timing-only with no decoder claim; AVI is decoded-frame evidence only for the bounded MJPEG/JPEG inspector. FPS, duration and frame count must be numerically consistent; malformed mappings and invalid numeric/codec metadata fail closed. Added regressions for mismatched profiles, false decode claims, invalid timing and the valid AVI evidence shape.

This does not add a video decoder, accept WebM, establish visual quality, register a ComfyUI Driver or change the blocked readiness state VIDEO_DRIVER_NOT_REGISTERED. Developer-local validation is pending.


## 2026-12-12 — Video inspection evidence consistency validated

The strict typed ComfyUI video inspection evidence increment has developer-reported local validation on main 7d7bc2b5b5bd8797010919814c563ef8e398c181: 144 focused tests passed, Ruff passed, compileall and repository-root diff-check completed without diagnostics. The blocked decision remains in force: `VIDEO_DRIVER_NOT_REGISTERED`. This validation is not evidence of production video generation capability.

## 2026-12-12 — Batch F native host network-isolation blocker

The dedicated ComfyUI XPC service remains a fail-closed IPC scaffold. Source inspection confirms its only explicit entitlement is App Sandbox and that launch/cancel/stop are rejected. Apple's App Sandbox network client/server entitlements are coarse connection-initiation permissions; for TCP they do not constrain data flow or express a loopback-only egress policy. Thus the current entitlement model does not yet prove the stock ComfyUI HTTP API can be made available without also giving hostile Custom Node code a network path.

Do not add network entitlements or enable the process supervisor until a supported signed-Release architecture proves the local control channel and hostile-node egress denial simultaneously. Required proof includes direct TCP/UDP/DNS and subprocess egress attempts, exact filesystem scope, actual child sandbox/entitlement inspection, process-incarnation attestation, cancellation and orphan reaping. Full re-entry criteria are in `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11.

This is a refinement of the existing blocked decision, not a new implementation or capability. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; no ComfyUI image/video Driver or Custom Node execution is enabled.

## 2026-12-12 — Network isolation architecture spike refinement

The Network Extension Content Filter is not a general consumer baseline: Apple's current documentation says macOS content filters are System Extensions and product-build NEFilterManager configurations are limited to supervised devices. Do not add this dependency to the default host architecture without an explicit managed-device product decision.

A candidate proof direction is a child process inheriting the dedicated XPC service's App Sandbox, with no network client/server entitlement, while ComfyUI's aiohttp control API is moved from TCP to a private AF_UNIX socket. The XPC service would proxy only fixed, bounded operations; no broad App Group or loopback TCP path is proposed. Apple's docs establish the sandbox-inheritance mechanism and aiohttp's UnixSite API, but they do not prove AF_UNIX permission or actual TCP/UDP/DNS denial for this exact host.

Next: implement a test-only signed-Release proof harness. It must prove local AF_UNIX success and direct IPv4/IPv6 TCP, UDP, DNS, subprocess/grandchild egress failure at the syscall, plus exact filesystem scope and bookmark behavior. Do not enable production launch, Custom Nodes, or Driver capability until all gates pass. Existing blocked state remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Isolation proof harness scope locked (NO READINESS CHANGE)

The next bounded source slice is a test-only macOS fixture under the actual signed Release ComfyUI XPC sandbox profile. Acceptance requires AF_UNIX positive control, kernel-level IPv4/IPv6 TCP and UDP/DNS/raw-socket egress denial, subprocess/grandchild and inherited-descriptor checks, exact filesystem/bookmark scope, and cancellation/orphan cleanup. Ambiguous transport errors are inconclusive. The fixture must not expose production launch APIs or change capability flags. If exact production-profile testing is not possible without altering the security boundary, stop and preserve `VIDEO_DRIVER_NOT_REGISTERED`. See protocol §11.12.


## 2026-12-12 — Evidence acceptance model added (NO READINESS CHANGE)

Added test-target-only evidence validation for exact service/child signing identity, Release configuration, sandbox entitlements and complete positive/negative probe observations. It rejects timeout/refusal/unsupported outcomes as network-denial proof. The evaluator is not a syscall harness and runs as part of RunnerTests; it does not qualify macOS isolation. A signed-Release test-only execution path under the actual XPC sandbox remains blocked. `VIDEO_DRIVER_NOT_REGISTERED` remains.

## 2026-12-12 — Evidence evaluator local XCTest result (NO READINESS CHANGE)

Developer-reported local Xcode test run on source HEAD `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. The RunnerTests suite and all seven ComfyUI isolation evidence evaluator tests passed. This validates the test-only evidence acceptance model and existing fail-closed host contract regressions only; it is not an OS sandbox probe or signed Release host qualification. No production launch API or capability was enabled. `VIDEO_DRIVER_NOT_REGISTERED` remains the video readiness state.

## 2026-12-12 — Isolation proof harness execution-path blocker (NO READINESS CHANGE)

Inspection of `Runner.xcscheme` and `Runner.xcodeproj/project.pbxproj` shows the shared test action uses Debug and hosts `RunnerTests` inside the Runner app. The ComfyUI XPC target has no test-only probe entry point; its current service interface still rejects all lifecycle operations. Thus existing RunnerTests cannot execute network/filesystem probes inside the actual signed Release ComfyUI XPC sandbox.

Do not mistake Release compilation of a hosted Runner test for XPC sandbox execution. Do not add a generally callable production diagnostic XPC API or create a copied, unverified entitlement profile. First establish an auditable mechanism for fixed probes to run under the exact production signed Release service sandbox. No probe harness or isolation capability is claimed by this review. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged. Normative detail: protocol §11.12.2.


## 2026-12-12 — First same-target Release XPC probe source slice (NO READINESS CHANGE)

Implemented a compile-time-only fixed XPC smoke probe in the existing ComfyUIHostService target. A dedicated Release test scheme invokes it through the launchd-managed XPC service; it returns the service's own PID and signed identity and executes an AF_UNIX socketpair positive control inside that service. Added a script to compare the test service's signed entitlements/identity/Info.plist against a separately built ordinary production Release archive and assert the production binary omits the test selector. This is not a network/filesystem/child-process sandbox test and does not collect sandbox violation attribution. Local Xcode and archive validation remain pending. No production capability or readiness change; `VIDEO_DRIVER_NOT_REGISTERED` remains.


## 2026-12-12 — Release XPC smoke-probe compile correction (NO READINESS CHANGE)

The developer-provided run of `./desktop/macos/scripts/run_comfyui_isolation_tests.sh` failed while compiling the Release ComfyUIHostService target: Swift reported that `SecCode` could not be passed to the `SecStaticCode` parameter of `SecCodeCopySigningInformation`. The probe now explicitly converts the running code object with `SecCodeCopyStaticCode` before reading its signing metadata. The failure occurred before XPC launch or test execution; all host capabilities remain false, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains the video state. The corrected source still requires a fresh local macOS run.


## 2026-12-13 — T2V API/Chat source integration (BLOCKED READINESS UNCHANGED)

The earlier blocked-decision record predates the new ADR-144 source increments. A reusable ComfyUI video Driver, Trusted Local Python process Host/composition, typed Backend T2V Provider/API bridge and Desktop Chat dispatch are now present in source. The default application still does not invoke the composition hook, and no release-owned request/readiness resolver, production Runtime record, versioned video workflow template, admitted node-package closure or qualified Host deployment is supplied. Therefore VIDEO_DRIVER_NOT_REGISTERED remains the default production readiness outcome; source presence must not be interpreted as a registered/ready Provider or model-backed inference. The Chat route is currently T2V-only. Trusted Local provides no OS sandbox, network-egress restriction or filesystem isolation.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Provider management now offers pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as explicit ComfyUI Driver candidates. The user must choose Add Local AI Provider; Desktop sends only the canonical repository:revision identity and Driver ID, never a path. Backend reprojects the canonical managed inventory and still requires configured release-owned request/readiness resolvers. The existing GGUF/Wan component-download flow is unchanged. No model is auto-registered merely because it was downloaded.

This source increment has not been run through Flutter tests/analyzer/format. Production readiness remains blocked until exact Runtime, workflow and node-package catalogs plus a functioning Host are configured.
