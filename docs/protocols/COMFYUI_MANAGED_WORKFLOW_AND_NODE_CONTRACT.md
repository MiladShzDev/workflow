## 2026-12-13 — User-owned ComfyUI workflow execution amendment (NORMATIVE; IMPLEMENTATION IN PROGRESS)

This amendment supersedes the earlier requirement that every user workflow must resolve through an MYAGENT-owned template catalog and every user-selected Node must appear in an MYAGENT-owned admission catalog.

### Ownership

The user owns the selected ComfyUI Runtime, model weights/catalogs, workflow graphs, core/custom Nodes, package dependencies and their trust/compatibility decisions. MYAGENT does not certify these assets and must not reject them solely because they are absent from an MYAGENT catalog.

The user's ComfyUI workflow is the intended execution input. The product integration must preserve the graph selected by the user and submit it through the local ComfyUI API. MYAGENT may validate the transport envelope, bound JSON/payload sizes, bind requests to its configured local endpoint, enforce cancellation/deadlines and validate returned artifacts. These controls are not workflow admission or model-family allowlisting.

### Trusted Local and Custom Nodes

Custom Node execution is opt-in. When enabled in Trusted Local mode, ComfyUI loads the Custom Nodes installed in the user's selected ComfyUI environment. They execute with the user's local account privileges. This mode does not provide an OS sandbox, network-egress denial, filesystem confinement or protection from malicious Custom Nodes. The user is responsible for selecting and trusting installed Nodes.

The MYAGENT-managed node-package catalog and UMRP installation flow remain optional features for users who explicitly choose MYAGENT-managed package installation. They are not a prerequisite for user-installed Nodes.

### Image and video

The common ComfyUI integration must support both image and video outputs and must not require a separate MYAGENT Driver for each model family. Output type, byte limits, media signature checks, inspection and transient-asset handling remain MYAGENT responsibilities. The current T2V-only API and typed-template execution service are transitional and do not satisfy the final contract.

### Implementation status

The current source increment allows enable_custom_nodes to be explicitly selected for the Trusted Local launch plan, propagates the option through local video composition, and records the choice in process attestation. The native user-workflow graph submission path and family-neutral image/video Product API remain pending.

## 11.17 — Managed data-root binding in process launch identity

`ComfyUIProcessLaunchSpec` MUST identify one absolute, non-symlink `comfyui_data_root`. The root MUST already exist as a directory and MUST contain non-symlink directory namespaces `models/`, `input/`, and `output/`, matching `ComfyUIManagedArtifactResolver`. The root path is included in `filesystem_scope_fingerprint`; changing the data root therefore changes the launch identity and invalidates prior host attestation. This validates the declared namespace only. A future native host must still map the same root into ComfyUI's base/input/output/model configuration and independently prove its effective filesystem access. Trusted Local does not claim filesystem confinement. This change does not enable process launch.

undefined

## 11.4 UMRP-consented node-package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Batch F package lifecycle now has a concrete acquisition/publication component. `build_comfyui_node_set_consent_review()` converts the pre-install Runtime/node-set binding into the existing UMRP `RuntimeConsentReview` shape. Its persisted one-use identity uses the composite binding fingerprint, so the approval covers both the exact signed Runtime candidate and exact node-package dependency plan. Review output includes package IDs, versions, package fingerprints, immutable source revisions, licenses, provenance, file counts and byte counts.

`ComfyUINodePackageSetInstaller.install_approved()` accepts only an exact reviewed/current review pair and consumes the existing `RuntimeConsentDecisionStore` approval before network acquisition. It fetches each declared file from the exact GitHub repository and immutable source revision, rejects redirects, and checks exact size and SHA-256 before staging. The staged package trees are published as immutable package-ID directories using atomic per-package renames under a cross-process store lock. Existing package directories are reused only after exact verifier measurement. Final closure measurement must equal the pre-consented plan and Runtime/node-set binding.

This is package-file acquisition/publication only. It does not execute/import Custom Nodes, run prestartup scripts, launch ComfyUI, activate a Runtime, or provide OS process isolation. The review/decision/operation API is now connected through the existing Runtime Consent and durable Runtime install operation authorities. Application bootstrap exposes `register_comfyui_node_admission_catalog()`; no production package records are registered by default, so the endpoint remains fail-closed until a trusted immutable catalog is supplied. No image/video Driver is registered. macOS Helper/XPC isolation remains a hard gate before Python execution.

## 11.5 Backend UMRP review and durable package operation API (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now exposes `POST /api/v1/native-inference/runtime-consent/comfyui/node-package-review`. Its strict request contains only `runtime_version` and application-catalog `root_package_ids`; no package metadata, source URLs, fingerprints, workflow JSON or filesystem paths are accepted from Desktop. The catalog is registered by trusted application bootstrap through `register_comfyui_node_admission_catalog()`; absence of that immutable catalog returns `COMFYUI_NODE_ADMISSION_CATALOG_UNAVAILABLE` and fails closed.

The review service resolves the exact signed ComfyUI Runtime candidate through the existing Runtime candidate provider, compiles the recursive package-set plan from the app-owned catalog, and binds both into the composite UMRP review identity. The short-lived review session retains its typed binding server-side. The existing `POST /decisions` path re-resolves the Runtime candidate and catalog plan before recording consent. Approval starts the existing SQLite-backed `RuntimeInstallOperationManager`; the operation runner revalidates once more, invokes `ComfyUINodePackageSetInstaller`, and the installer consumes the existing `RuntimeConsentDecisionStore` one-use approval before acquiring files. Existing operation status/cancel/recovery routes are reused. Installer errors retain stable operation error codes.

The package store is created only after approval beneath the already-existing private app-state root. This remains inert-file acquisition/publication only. The production node catalog is not populated by default, and this increment does not import/execute Custom Nodes, run prestartup scripts, start ComfyUI, supply macOS Helper/XPC isolation, or register production image/video Drivers. Focused API/service tests, Ruff, compileall and root diff-check are pending developer-local validation.


## 11.6 Backend ComfyUI process-supervisor boundary (SOURCE COMMITTED; NATIVE HOST PENDING)

`backend/agent/inference/comfyui_process_supervisor.py` defines the Backend lifecycle gate for a ComfyUI process. The launch identity binds the exact Runtime version/fingerprint, node-package-set fingerprint, executable/runtime/package-store/model roots and their filesystem-scope fingerprint. The Backend accepts process creation only through an injected native `ComfyUIProcessHost`; there is deliberately no `subprocess` fallback. Host capability discovery must establish signature-verified helper identity, process sandboxing, network-egress denial and exact filesystem-scope enforcement. Custom Node mode additionally requires an explicit host capability. The returned attestation binds the process ID plus start-incarnation identity, loopback-only endpoint, Runtime/package/filesystem fingerprints and sandbox controls. The supervisor rechecks host ownership synchronously through `is_owned_process()`, suitable for injection into `ComfyUIExecutionApiClient`, and serializes start/stop/replacement.

This increment does not implement the native macOS XPC host, helper signing/entitlements, actual ComfyUI process launch, network/filesystem sandbox profile, Runtime candidate source/manifest or production package/template records. A test fake exercises the Backend state machine only; it is not evidence of OS isolation. No Custom Node execution or image/video Driver registration is enabled until the native host and its target-macOS adversarial tests exist.


## 11.7 Batch F native macOS host audit and implementation boundary (2026-12-12)

The existing OfflineRuntimeService / OfflineRuntimeWorker XPC pair is **not** a ComfyUI process host and must not be repurposed as one:

- Its Worker command enum and invocation builder admit only the fixed environment-create, verified-wheel-install and environment-validation operations. They do not provide a persistent server start/stop lifecycle or a ComfyUI launch contract; request data cannot select an executable or arbitrary arguments.
- The Service intentionally enables Worker command execution only in DEBUG; Release/Profile report execution disabled. It is therefore not a production process-launch authority.
- The Service entitlement file grants App Sandbox and the existing offline-runtime App Group only. The Worker has App Sandbox plus sandbox inheritance. Neither target declares com.apple.security.network.server; the Worker preflight explicitly rejects a network-client entitlement. This is a suitable posture for its fixed offline package operations, not evidence that a local ComfyUI HTTP/WebSocket endpoint can be hosted safely.
- Its staging App Group and wheel workspace are not an exact ComfyUI Runtime/node/model filesystem scope. Reusing them would widen the existing Runtime installation boundary and would not establish least-privilege access for arbitrary Custom Node Python.

**Decision:** keep the Offline Runtime XPC protocol, signing identity, entitlements, Worker allowlist and staging store unchanged. Batch F must add a separate ComfyUI-specific native XPC host target and protocol. It must not advertise host readiness merely because an XPC connection succeeds or a helper signature is valid.

The separate host must prove, in a signed Release build on macOS, all of the following before the Backend may receive positive host capabilities: (1) exact helper bundle/code-signing identity and Team binding; (2) child-process sandbox inheritance and effective entitlement posture; (3) denial of arbitrary network egress while preserving only the explicitly designed MYAGENT-to-ComfyUI local control channel; (4) exact filesystem scope for the selected Runtime, immutable node-package closure, model roots and request-owned temporary/output roots, without relying on a broad shared App Group as proof of path isolation; (5) PID plus process-start-incarnation and executable identity attestation bound to the exact launch request; and (6) bounded startup, ownership revalidation, cancellation, termination and orphan reaping. Loopback binding, ComfyUI's offline flag, or the existing Worker no-network check alone do not satisfy these requirements.

Custom Node execution remains disabled until the same child-process boundary is adversarially shown to deny egress and out-of-scope filesystem access even when node code attempts to bypass ComfyUI's own API restrictions. If the macOS sandbox cannot provide the required local-channel/egress split and exact storage scope, the host must remain unavailable rather than weakening the boundary. This audit adds no host implementation, no process launch, no Runtime activation and no image/video Driver registration. The next source increment is the dedicated XPC target and a fail-closed capability/attestation protocol, followed by signed macOS build and adversarial XCTest acceptance.


## 11.8 — Batch F dedicated ComfyUI XPC service scaffold (ADR-144)

A separate `ComfyUIHostService.xpc` target is now defined and embedded by the macOS Runner. It does not reuse the Offline Runtime XPC Service, Worker, App Group or staging store. Its dedicated entitlement set currently grants only App Sandbox; no network client/server entitlement or shared App Group is granted.

The XPC contract binds a launch request to schema version, request ID, exact Runtime fingerprint, exact node-set fingerprint and filesystem-scope fingerprint. Payloads and identifiers are bounded and validated. The client pins the XPC peer to the dedicated service bundle identifier plus the expected Team ID; the service pins inbound peers to the Runner bundle identifier plus the same Team ID. The capability response is fail-closed and exposes separate booleans for helper identity, child sandbox, egress denial, exact filesystem scope, Custom Node support and process launch.

**Critical limitation:** this is a service/contract scaffold only. The service deliberately refuses launch, cancel and stop requests with `COMFYUI_HOST_ISOLATION_NOT_QUALIFIED`. It launches no process, exposes no ComfyUI endpoint, grants no Custom Node execution and does not attest a child process. The service must not be interpreted as a qualified isolation boundary. Signed Release validation, child sandbox/egress/filesystem adversarial tests, process-incarnation attestation and lifecycle implementation remain required before any capability may become true.


## 11.9 — Common video-output inspection at workflow boundary (ADR-144 Batch F)

The composed `ComfyUIWorkflowExecutionService` must not treat a successful ComfyUI prompt/history response or a video media signature as sufficient output acceptance. After the execution API returns the exact declared output-node artifacts, every `video` artifact is passed to the existing `inspect_video_output()` common contract before a successful workflow result is returned.

Inspection is offloaded from the asyncio event loop and performed sequentially to avoid spawning unbounded concurrent parser work. The aggregate bytes across one returned video artifact set are capped at 512 MiB; the common inspector independently enforces its per-artifact 256 MiB ceiling and supported-container metadata checks. The immutable workflow result carries typed inspection evidence (container, codec, dimensions, frame count, FPS, duration and inspection depth). Malformed, mismatched or unsupported video formats fail closed with `COMFYUI_WORKFLOW_VIDEO_OUTPUT_INVALID`; WebM remains unsupported because the shared inspector does not accept it. Image outputs retain their existing behavior.

This is output-contract integration only. It does not create a production ComfyUI workflow template, qualify a Runtime/process host, register a ComfyUI image/video Driver, or change the blocked video readiness reason `VIDEO_DRIVER_NOT_REGISTERED`. Local focused validation is pending.


## 11.10 — Strict ComfyUI video-inspection evidence consistency (ADR-144 Batch F)

The immutable ComfyUI video inspection value is an acceptance boundary, not a bag of loosely typed metadata. It must enforce the common inspector's exact supported profile:

- MP4: video/mp4, .mp4, one of the common inspector's admitted MP4 video sample-entry codecs, container_and_timing, and unavailable_no_approved_video_decoder.
- AVI: video/x-msvideo, .avi, MJPEG/JPEG, decoded_frames, and complete; the AVI inspector's tighter frame-count and dimension limits remain in force.
- Both profiles require finite positive FPS/duration within the workflow limits and a frame-count/time relationship consistent within a bounded floating-point tolerance. Booleans, non-finite values, unbounded codec strings, mismatched container/media/extension tuples and unsupported decode claims are rejected with COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID.

This check does not claim perceptual quality. MP4 remains metadata/timing-only because no approved MP4 decoder is available in this contract; AVI's decoded-frame status is accepted only for the existing bounded MJPEG decoder path. No ComfyUI Driver is registered by this contract hardening.


## 11.10.1 — Validation result

Developer-reported local validation after updating to main commit 7d7bc2b5b5bd8797010919814c563ef8e398c181: 144 focused ComfyUI tests passed; targeted Ruff passed; targeted compileall and root diff-check completed without diagnostics. The strict typed inspection evidence contract in §11.10 is accepted. This does not alter the capability boundary: no approved MP4 decoder, production ComfyUI host/Runtime, model-specific production template/catalog, or registered image/video Driver is implied.

## 11.11 — Native host network-isolation blocker and re-entry gate (ADR-144 Batch F)

The current ComfyUI XPC target is **not a usable process host**. Its entitlement file grants only `com.apple.security.app-sandbox`; the Xcode target disables injected base entitlements for both Debug and Release. The service can communicate with Runner over XPC, but it has no declared network-client or network-server entitlement and deliberately launches no child process.

This is a material architectural constraint for the stock ComfyUI HTTP API:

- Apple documents `com.apple.security.network.client` as permission to initiate outgoing connections to a server on another machine **or the same machine**.
- Apple documents `com.apple.security.network.server` as permission to listen for incoming network connections.
- For TCP, Apple states that these entitlements restrict connection initiation, not the subsequent flow of data. They are coarse capability grants, not a destination allowlist or proof that arbitrary Custom Node code cannot reach external hosts.
- Consequently, adding the client/server entitlements to make a loopback ComfyUI HTTP endpoint work does not establish loopback-only access or network-egress denial. Conversely, retaining the current network-entitlement-free helper does not establish that the stock TCP/HTTP ComfyUI API can be hosted inside that sandbox.

References: Apple Developer Documentation — [network client entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client), [network server entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.server), and [Configuring the macOS App Sandbox](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox) (reviewed 2026-12-12).

**Decision:** keep the XPC service fail-closed. Do not add network entitlements, enable launch, mark `networkEgressDenied` true, or enable Custom Node execution on the basis of loopback binding, origin checks, proxy configuration, `--listen 127.0.0.1`, or ComfyUI's offline flag. None of those is evidence that hostile Python node code cannot create its own network connection. Do not reuse the Offline Runtime Worker or weaken the process boundary to make the HTTP path work.

**Required next design proof before implementation:**

1. Select a supported, distributable macOS enforcement architecture that permits only the explicitly required MYAGENT↔ComfyUI control path while denying direct outbound TCP/UDP/DNS and alternate network APIs from ComfyUI and every Custom Node subprocess. The policy must be enforced below the Python/ComfyUI layer and must not depend on nodes honoring a proxy.
2. Demonstrate that the same enforcement remains active in a signed Release build, after child-process creation, and after process restart. Record the effective sandbox/entitlement posture of the actual ComfyUI process, not merely the XPC service.
3. Demonstrate exact filesystem confinement for the Runtime, immutable node-package closure, approved model roots, and request-owned temporary/output roots. A shared App Group or path fingerprint alone is not enforcement.
4. Bind the attested PID, process-start incarnation and executable identity to the exact launch request; prove ownership revalidation, bounded startup, cancellation, termination and orphan reaping.
5. Add adversarial tests that attempt direct socket APIs, DNS, IPv4/IPv6, TCP/UDP, subprocess-based egress and filesystem escape from admitted node code. The required local control path must pass while every unauthorized path fails.
6. If a supported macOS architecture cannot satisfy both the local control channel and hostile-node egress denial, keep Custom Node execution unavailable and evaluate a stronger isolation substrate as a separate architecture decision. Do not weaken the boundary.

This decision narrows the next engineering task to a network-isolation architecture spike and proof harness. It does not change the existing XPC scaffold's behavior, enable a ComfyUI process, qualify a Runtime, populate production workflow/model catalogs, register an image/video Driver, or change the video readiness reason `VIDEO_DRIVER_NOT_REGISTERED`.

## 11.12 — Candidate local-control architecture: inherited sandbox + private UNIX socket (DESIGN SPIKE; NOT QUALIFIED)

The Network Extension content-filter candidate was evaluated against Apple's current deployment requirements. A macOS content filter is packaged as a System Extension, and Apple's `NEFilterManager` documentation states that product-build content-filter configurations can be created only on supervised devices. That makes this a poor default dependency for MYAGENT's general consumer desktop distribution. It remains a possible separately scoped managed-device option, not the baseline host design.

A more promising candidate for a bounded prototype is:

1. Keep `ComfyUIHostService.xpc` as the sole process-launch and control authority, with App Sandbox enabled and **no** network client/server entitlement.
2. Launch the ComfyUI runtime as a child of that XPC service using a narrowly controlled `posix_spawn` path. The child executable must use the exact App Sandbox inheritance entitlement set required for the selected distribution channel; for Mac App Store helper tools, Apple's documented set is exactly `com.apple.security.app-sandbox` and `com.apple.security.inherit`. No network entitlement is added.
3. Patch the pinned ComfyUI runtime's aiohttp server startup to use `aiohttp.web.UnixSite` instead of `web.TCPSite`, with a private socket path inside the XPC service's own container. The host service connects to that socket and exposes only bounded, fixed ComfyUI operations through its authenticated XPC interface. Runner/Backend must not connect to a loopback TCP endpoint or receive the socket path as a general filesystem capability.
4. Do not use a broad App Group for the socket. The child is intended to share the parent's inherited sandbox/container; the Runner communicates through the XPC host, not by opening the socket directly.
5. Keep the Runtime and immutable node closure inside the helper's controlled container where practical. For approved external model roots, evaluate explicit read-only security-scoped bookmarks passed to the child. Apple documents that sandbox rights dynamically added after process launch are not inherited by a child; therefore the child must establish any required bookmark scope itself, and the exact scope must be tested. Never treat a path fingerprint as filesystem enforcement.

**Evidence boundary:** Apple documents App Sandbox child-process inheritance and the exact helper entitlement pairing, and aiohttp documents `UnixSite` as a supported HTTP server transport. These facts make the design plausible, but they do **not** prove that the current ComfyUI Runtime can be patched cleanly, that AF_UNIX is permitted in the current XPC sandbox without network entitlements, or that all AF_INET/AF_INET6 TCP/UDP/DNS paths are denied. No positive host capability may be reported from this design note.

References:
- Apple, [Enabling App Sandbox Inheritance](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/EnablingAppSandbox.html) and [Embedding a helper tool in a sandboxed app](https://developer.apple.com/documentation/xcode/embedding-a-helper-tool-in-a-sandboxed-app).
- Apple, [Network client entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client) and [Network server entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.server).
- aiohttp, [UnixSite server reference](https://docs.aiohttp.org/en/stable/web_reference.html).
- Apple, [TN3134: Network Extension provider deployment](https://developer.apple.com/documentation/technotes/tn3134-network-extension-provider-deployment) and [NEFilterManager](https://developer.apple.com/documentation/networkextension/nefiltermanager).

**Mandatory prototype gates before any production host work:**

- In a signed Release XPC service, prove the exact child executable identity and effective inherited sandbox/entitlements after `posix_spawn` and `exec`.
- Prove a private AF_UNIX HTTP request/response and WebSocket-equivalent event path between the child and XPC parent with no App Group and no TCP listener.
- Prove direct AF_INET and AF_INET6 TCP connect attempts fail at the syscall with sandbox denial (not timeout, refused connection, missing route or a wrapper-level rejection); repeat for UDP send/receive, DNS resolution/network activity, raw sockets where available, and subprocess/grandchild attempts.
- Prove the required local UNIX socket still works while every unauthorized network path fails. Test inherited descriptors, socket path replacement, symlink races, stale socket cleanup and peer identity.
- Prove exact filesystem access for Runtime, node packages, approved model roots and request-owned temp/output roots. Include bookmark lifecycle, read-only enforcement, symlink/hard-link escape, directory traversal, descriptor inheritance and subprocess attempts.
- Prove that XPC proxy operations are fixed/typed, bounded by request/response byte caps and deadlines, cancellation-aware, and cannot become arbitrary filesystem, command or socket access.
- If any required local IPC or egress property cannot be demonstrated on the supported macOS versions and signed distribution build, reject this architecture and keep the host unavailable.

**Status:** CANDIDATE ONLY — no code, entitlement, Xcode target, Runtime startup, TCP/UNIX listener, process launch, Custom Node execution or Driver capability is enabled by this section. The next bounded implementation increment is a dedicated test-only isolation proof harness; it must not expose a production launch method or change the fail-closed capability response.


## 2026-12-12 — Test-only ComfyUI host isolation proof harness: implementation boundary

The next source increment is constrained to an isolated proof harness; it is not a production host implementation. The harness must be incapable of launching the ComfyUI Runtime or importing/executing Custom Nodes. It must not add a production XPC method, alter `ComfyUIHostCapabilities.failClosed`, grant network/App Group entitlements, or change `VIDEO_DRIVER_NOT_REGISTERED`.

**Target boundary:** add a dedicated test-only executable/fixture owned by the macOS test configuration and launched only by XCTest through the existing test host. It must run under the exact `ComfyUIHostService.xpc` signed Release sandbox profile (not a copied approximation). If Xcode cannot apply the production helper's effective sandbox profile to a test fixture without changing production entitlements or introducing a second unverified profile, stop and record the blocker rather than creating a misleading harness. The fixture accepts no caller-supplied command, executable path, socket path, hostname or filesystem path; all probe operations and destinations are compiled, fixed, bounded test constants.

**Required evidence, recorded per probe:** (a) exact signed executable identity and Team ID; (b) effective entitlements and sandbox container identity after exec; (c) syscall/API and errno/result; (d) whether the operation reached a remote listener, timed out, was refused, or was denied by sandbox; (e) child/grandchild identity and inherited descriptor inventory; (f) cleanup result. A timeout, connection refusal, missing route, DNS failure at a wrapper layer, or application-level rejection is not evidence of kernel sandbox denial.

**Probe matrix:**

1. Positive control: create a private AF_UNIX listener in the helper container; perform bounded request/response and event-stream traffic from the inherited child; verify peer credentials and reject a replaced socket inode/symlink race. No TCP listener is created.
2. Negative network controls: from the child, attempt IPv4 and IPv6 TCP to an XCTest-owned active listener; UDP send/receive to an active listener; DNS resolution followed by a network request; raw socket creation where supported; repeat from a fixed grandchild. Every prohibited syscall must return a sandbox-denial result, not an ambiguous network error. Record unsupported probes separately; unsupported is not PASS.
3. Descriptor controls: enumerate and test inherited descriptors; prove only explicitly required descriptors survive exec; prove the child cannot reuse an inherited Runner network descriptor.
4. Filesystem controls: verify read/write outcomes for the helper-owned Runtime fixture, immutable package fixture, approved read-only bookmark fixture, request-owned temp/output fixture and unrelated sentinel directories. Include `..`, absolute paths, symlink and hard-link escape, rename races, descriptor inheritance, bookmark stop/restart and child/grandchild access. Fingerprints alone are not enforcement evidence.
5. Lifecycle controls: bounded startup/deadline, repeated launch/cancel, cancellation during probe, abrupt child exit, stale socket cleanup, PID reuse/process-start incarnation distinction and orphan reaping. The fixture never launches ComfyUI itself.
6. Regression controls: existing Offline Runtime XPC and Worker behavior remains unchanged; existing ComfyUI XPC capability and launch/cancel/stop responses remain fail-closed.

**Acceptance rule:** all supported probes must produce reproducible signed-Release evidence on every supported macOS baseline. A probe that cannot distinguish sandbox denial from transport failure is inconclusive and blocks acceptance. If AF_UNIX cannot coexist with denial of all required egress paths, reject the candidate architecture. No capability bit may be set from partial evidence. This document defines test scope only; it does not claim that any probe has been implemented or executed.


## 2026-12-12 — Isolation evidence gate model (SOURCE ADDED; macOS probe NOT IMPLEMENTED)

Added a test-target-only, pure Swift evidence evaluator and focused XCTest class in `RunnerTests.swift`. The evaluator requires the exact ComfyUI XPC service identifier, pinned expected Team ID and child executable signing identifier, Release configuration, App Sandbox enabled with network client/server and App Groups disabled for both service and inherited child, plus one observation for every defined probe. AF_UNIX/runtime/bookmark positive controls require success; network/filesystem escape probes require direct sandbox-denial errno `EPERM` or `EACCES`; inherited descriptor review requires an explicit policy-satisfied result. Timeout, refusal, unsupported, arbitrary error, missing/duplicate probe or entitlement/identity drift fails closed.

**Scope limit:** this is only an evidence-shape/acceptance gate compiled into `RunnerTests`; it does not spawn a process, inspect signed entitlements, perform syscalls, create sockets, access bookmarks, or prove macOS sandbox behavior. The current Xcode scheme runs RunnerTests in Debug and the ComfyUI XPC target has Debug/Release configurations; therefore this evaluator must not be described as a signed-Release isolation test. A test-only execution path inside the actual signed Release XPC service sandbox is still required without adding a production XPC method or weakening/duplicating its entitlement profile. Host capabilities remain false and `VIDEO_DRIVER_NOT_REGISTERED` remains.


### Evidence classification hardening (source review)

The test-only evaluator requires a direct syscall failure with Darwin `EPERM`/`EACCES` and an independently recorded sandbox-violation observation. Errno alone is insufficient because ordinary filesystem permissions and unrelated failures can produce the same errno. Service and child network-client/network-server entitlement observations are validated independently. This remains an evidence-shape gate only; it does not collect syscall or sandbox audit evidence.

## 11.12.1 — Evidence evaluator XCTest result (2026-12-12)

Developer-reported local Xcode test run on source HEAD `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. The existing `RunnerTests` suite passed, and all seven `ComfyUIIsolationEvidenceTests` passed. This includes checks for complete probe coverage, direct sandbox-violation attribution in addition to EPERM/EACCES, positive-control and descriptor-audit outcomes, identity/entitlement drift, and ambiguous timeout/refusal/unsupported outcomes.

This result validates the pure evidence-shape evaluator and existing fail-closed XPC contract tests only. It does not execute the probe matrix in §11.12, launch a child under the actual signed Release XPC sandbox, inspect effective child entitlements, collect kernel sandbox-denial evidence, or qualify AF_UNIX/network/filesystem isolation. The XPC service still rejects launch/cancel/stop and all capabilities remain false. The next engineering gate remains the real test-only proof fixture under the production signed Release sandbox profile; if Xcode cannot exercise that exact profile without weakening or duplicating it, preserve the fail-closed boundary.

## 11.12.2 — Xcode execution-path blocker (2026-12-12; NO PROBE IMPLEMENTED)

A source inspection of the current Xcode project establishes that the specified proof harness cannot be honestly implemented by adding more assertions to the existing `RunnerTests` target:

- The shared `Runner` scheme's `TestAction` selects `Debug`.
- `RunnerTests` is a hosted unit-test bundle whose `TEST_HOST` is the Runner application. Its XCTest process is therefore not the ComfyUI XPC service process.
- `ComfyUIHostService` has only Debug and Release target configurations, uses the single production `ComfyUIHostService.entitlements` file, and has no test-only probe executable or test-specific XPC entry point.
- The service exports only capability inspection and the production launch/cancel/stop operations; launch/cancel/stop deliberately return `COMFYUI_HOST_ISOLATION_NOT_QUALIFIED`.
- The existing evidence evaluator is compiled into `RunnerTests`; its synthetic report fixture does not spawn a child, inspect the signed service/child entitlements, or collect kernel sandbox-denial evidence.

Consequently, changing the RunnerTests assertions, setting an XCTest environment variable, or running the current test suite in Release would not by itself cause a syscall to execute inside the actual ComfyUI XPC service sandbox. Adding a generally callable diagnostic XPC method to the production service would enlarge its shipped interface and is not accepted as a test-only boundary. Creating a second helper/service with copied entitlements would also fail the current requirement unless exact effective entitlement and signing-profile equivalence to the production service were independently demonstrated.

**Decision:** do not add a synthetic probe, test-only production API, duplicate sandbox profile, or capability flag. Keep the service's launch/cancel/stop responses and all capability fields fail-closed. Before writing the syscall harness, resolve and record an auditable mechanism that executes fixed, bounded probes under the exact production signed Release service sandbox without adding a generally callable production diagnostic surface. If that cannot be done, retain the blocker rather than treating a Runner-hosted test as isolation evidence.

This is a source/Xcode-project review only. No Xcode build, signed Release service launch, sandbox syscall, network listener, filesystem/bookmark attack, child-process test, or cleanup test was run in this increment. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 11.12.3 — Same-target Release test-only XPC probe path (DESIGN RESOLUTION; NOT IMPLEMENTED)

The Xcode execution-path blocker in §11.12.2 has a candidate resolution that avoids both a second helper target and a copied entitlement file. Reuse the **existing ComfyUIHostService target** and its normal **Release** build configuration for a dedicated test scheme:

1. The test scheme's TestAction selects **Release**, not Debug, and runs the hosted RunnerTests bundle against the Release Runner host. The test runner only orchestrates the XPC session and evaluates returned evidence; it does not claim that its own process is the sandbox under test.
2. Add a compile-time-only COMFYUI_ISOLATION_PROBE gate around a narrow probe method in the existing ComfyUI XPC protocol/service source. The method is present only when that compile condition is explicitly enabled for the dedicated isolation-test build. The production Release archive is built without the condition, so its exported XPC protocol has no diagnostic method. Do not use a runtime environment variable, command-line switch, preference, or caller-provided payload to enable probes.
3. The test build must keep the existing service target, Release configuration, ComfyUIHostService.entitlements path, CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO, Info.plist, PRODUCT_BUNDLE_IDENTIFIER, deployment target, signing Team and code-signing requirements. Do not add a second service target, entitlement file, App Group, network entitlement or alternate signing identity.
4. The probe method accepts no caller-supplied executable, command, path, hostname, socket address, probe selection or arbitrary data. It runs a compile-time fixed, bounded probe suite and returns typed observations. It must not launch ComfyUI, import Python, load Custom Nodes, or provide general process/filesystem/network diagnostics.
5. The probe operations execute inside the XPC service process itself. Child/grandchild probes are spawned only from fixed test code by that service and are used to measure inherited sandbox behavior. XCTest must connect to the embedded XPC service through the normal launchd-managed XPC service name; it must not call a local copy of the probe functions as a substitute.
6. Build a separate ordinary production Release archive without the compile condition. Compare the test service's signed effective entitlement dictionary against the production archive's service entitlement dictionary after canonical plist normalization. Also compare the service bundle identifier, Team ID, designated signing requirement, XPC Info.plist identity/type fields and the relevant Release signing/build settings. A mismatch is an automatic inconclusive result. Do not compare CDHash or claim byte-identical executables: the test-only compile gate necessarily changes the executable code.
7. Record the distinction explicitly in evidence: this mechanism can establish equivalence of the signed sandbox entitlement/profile and service identity, not equivalence of executable bytes or production service logic. If the security acceptance requirement is later tightened to require the exact production executable bytes, this test-only build is insufficient and the gate remains blocked.

The compile condition must be scoped to the isolation-test invocation and the existing XPC service plus the test-side protocol declarations. The production Archive action must never inherit it. Add a regression/build assertion proving that a normal Release archive does not contain or export the probe method. A production archive remains the comparison authority; a test build is never shipped.

**Acceptance sequence:** (a) inspect resolved Xcode build settings for the test and production Release builds; (b) compare signed service identity and normalized effective entitlements; (c) connect to the launchd-started XPC service and prove the returned service PID/code-signing identity matches the inspected executable; (d) execute the fixed probe matrix in §11.12 and collect sandbox-attributed syscall evidence; (e) prove the production archive has no probe selector/method and still returns only the fail-closed public capabilities/operations; (f) repeat on each supported macOS baseline. A timeout, connection refusal, missing route, wrapper rejection or ordinary permission error remains inconclusive.

**Status:** this is a design resolution for the Xcode execution-path problem, not an implemented harness or isolation PASS. No source, scheme, build setting, entitlement or Xcode target changed in this increment. AF_UNIX permission, network denial, filesystem/bookmark scope, child inheritance and lifecycle cleanup remain unproven. All production capabilities stay false; launch/cancel/stop stay fail-closed; Custom Node execution stays disabled; ComfyUI video remains VIDEO_DRIVER_NOT_REGISTERED.


## 11.12.4 — First same-target Release XPC probe slice (SOURCE COMMITTED; MACOS VALIDATION PENDING)

The repository now has the first implementation slice of the §11.12.3 mechanism:

- The shared XPC protocol, service implementation and Runner XPC client expose `runIsolationProbeEvidence` only under the compile-time condition `COMFYUI_ISOLATION_PROBE`. The ordinary production Archive action does not set this condition.
- The method accepts no arguments. It obtains the running service's PID with `getpid()`, obtains its running `SecCode` with `SecCodeCopySelf`, converts that object to an on-disk `SecStaticCode` using `SecCodeCopyStaticCode`, and reads the code-signing identifier/Team ID from `SecCodeCopySigningInformation`. It then performs one fixed AF_UNIX `socketpair` byte round-trip in the XPC service process. The response is typed, bounded to 4 KiB and contains no caller-controlled command, path, host or probe selector.
- A dedicated shared `ComfyUIIsolationTests` scheme selects Release for the hosted RunnerTests action. The existing `ComfyUIHostService` target, production Info.plist, production entitlement file, bundle identifier, deployment target and signing configuration are reused unchanged.
- `desktop/macos/scripts/run_comfyui_isolation_tests.sh` runs the Release test scheme with the compile condition, builds a separate normal production Release archive without it, and compares signed service entitlements, designated requirement, Team/Bundle identity and XPC Info.plist identity/type fields. It also rejects a production service executable containing the test-only selector.

This is deliberately only a **service identity + AF_UNIX positive-control smoke probe**. The returned PID is not yet independently rebound to a process audit token by the test host. It does not collect sandboxd violation attribution and does not probe IPv4/IPv6 TCP, UDP, DNS, raw sockets, child/grandchild inheritance, inherited descriptors, runtime/model bookmark access, out-of-root filesystem denial, symlink/hardlink escapes, cancellation or orphan cleanup. Therefore it cannot satisfy the existing `ComfyUIIsolationEvidenceReport` acceptance model and does not qualify the host. A failed AF_UNIX positive control, missing signing metadata, XPC timeout/refusal or archive mismatch is a hard test failure/inconclusive result, never a denial PASS.

No production XPC selector, entitlement, capability flag, launch/cancel/stop behavior, Custom Node execution or Driver registration is enabled. The normal production archive must be built without `COMFYUI_ISOLATION_PROBE`; the test-specific service bundle is never shippable. Local macOS Xcode execution and signed archive comparison are pending.


## 11.12.5 — Security.framework Swift SDK type correction (SOURCE COMMITTED; MACOS VALIDATION PENDING)

The first developer-local execution of `run_comfyui_isolation_tests.sh` reached the Release `ComfyUIHostService` compile and failed because the installed Swift SDK imports `SecCodeCopySigningInformation` with a `SecStaticCode` parameter, while `SecCodeCopySelf` returns `SecCode`. The service now explicitly calls `SecCodeCopyStaticCode` and passes the unwrapped static-code result to `SecCodeCopySigningInformation`. Every Security.framework call remains checked; failure to obtain either code object or signing metadata returns no probe evidence (fail-closed).

This adapts the implementation to the documented Security.framework API shape. It does not validate the signature dynamically, bind the returned PID to an independently collected audit token, or add any isolation evidence beyond the existing service identity fields and AF_UNIX positive control. The local run stopped at compilation, so no XPC service launch, XCTest, archive comparison or syscall probe completed. Re-run the macOS isolation script on this source revision; no validation PASS is claimed.


## 11.12.6 — Earlier Release Runner XCTest baseline (2026-12-13; SUPERSEDED BY ORCHESTRATION RUN)

An earlier standalone `ComfyUIIsolationTests` Release scheme run completed with **TEST SUCCEEDED**, but did not define `COMFYUI_ISOLATION_PROBE`; the conditional live XPC test was therefore not compiled or run. That result accepted only the evidence-shape evaluator and existing fail-closed Runner/XPC contract tests. It did not exercise the AF_UNIX smoke probe or compare signed test/production service bundles.

The subsequent developer-reported `run_comfyui_isolation_tests.sh` run is recorded in §11.12.7 and the project validation log. It invokes the compile-time probe, performs the live XPC/AF_UNIX smoke test, builds the normal production Release archive, and compares signed service metadata. It still does not qualify network denial, filesystem confinement, child inheritance or sandbox-attributed denials. All production capabilities remain false.

## 11.12.7 — Independent live XPC process-code identity cross-check (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The dedicated Release XPC smoke test now independently resolves the probe-reported service PID through Security.framework using `SecCodeCopyGuestWithAttributes` with the kernel code-signing root and `kSecGuestAttributePid`. It applies a dynamically validated code requirement pinned to the exact ComfyUIHostService bundle identifier and expected Team ID with `SecCodeCheckValidity`, then obtains the resolved process's static code and compares the signed identifier and Team ID with the identity returned by the service. The test also rejects a PID equal to the hosted RunnerTests process.

This is a PID-based live-process code-identity cross-check using public Security.framework APIs. It is stronger than trusting the service's self-reported PID and signing strings alone, but it is **not an XPC-message audit-token binding** and must not be described as one. The XPC response still supplies the PID being resolved; no audit token is extracted from the NSXPC message. This increment does not prove sandbox policy, egress denial, filesystem confinement, child inheritance, descriptor hygiene, sandbox-violation attribution or lifecycle cleanup.

The test remains compiled only under `COMFYUI_ISOLATION_PROBE`; the production Release archive does not contain the test selector. No production capability, entitlement, launch/cancel/stop behavior, Custom Node execution or Driver registration changes. Developer-local macOS XCTest and signed-Release orchestration validation are pending. Keep every host capability fail-closed and ComfyUI video unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

API references: [SecCodeCopyGuestWithAttributes](https://developer.apple.com/documentation/security/seccodecopyguestwithattributes%28_%3A_%3A_%3A_%3A%29), [SecCodeCheckValidity](https://developer.apple.com/documentation/security/seccodecheckvalidity%28_%3A_%3A_%3A%29), and [Guest Attribute Dictionary Keys](https://developer.apple.com/documentation/security/guest-attribute-dictionary-keys).

## 11.12.8 — Public NSXPCConnection peer-PID binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compile-time-only Runner probe launcher captures NSXPCConnection.processIdentifier from the same live connection that delivered the XPC reply. It requires this public Foundation peer-process PID to be positive and exactly equal to the PID reported by ComfyUIHostService, then resolves that PID through Security.framework and validates its live code identity against the pinned service bundle identifier and Team ID. The launcher runs from the probe-enabled Release app outside the XCTest action so the embedded service is launched with its own declared Release entitlements. This cross-check prevents the service response from selecting an unrelated PID for the independent code-signing lookup.

Apple documents `NSXPCConnection.processIdentifier` as the PID of the connecting process and describes it as usable for connection acceptance decisions ([Apple documentation](https://developer.apple.com/documentation/foundation/nsxpcconnection/processidentifier)). The API exposes a PID, not an audit token. Do not describe this as PID-reuse-proof process-incarnation binding or an XPC-message audit-token check. The test uses public Foundation and Security.framework APIs only; no private NSXPCConnection property or private selector is accessed.

The developer-reported v5 run passed the then-current XCTest-hosted probe revision, candidate metadata/digest preflight, strict XPC signatures/designated requirements, Info.plist metadata and clean Release/production signed-entitlement and identity comparison. That historical result is not validation of the newer clean Release app launcher or the IPv4 TCP probe described in §11.12.9. The supplied v5 transcript did not include git rev-parse HEAD; it is not attributed to a local commit SHA. Production host capabilities remain fail-closed, Custom Node execution remains disabled, and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


## 11.12.9 — Clean Release IPv4 TCP egress probe (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The test harness now separates ordinary XCTest coverage from the live sandbox probe. XCTest no longer invokes the XPC diagnostic method, because XCTest signs nested host services with test-runner entitlements that can differ from the service target's declared Release profile. The dedicated COMFYUI_ISOLATION_PROBE Release build instead adds a compile-time-only --comfyui-isolation-probe entry point to Runner. The orchestration rebuilds the app outside the XCTest action and launches its executable directly; that Runner process connects through the normal launchd-managed XPC service name. The probe selector and app entry point are absent from the ordinary production Archive.

The XPC service performs one fixed IPv4 TCP connect to loopback 127.0.0.1:43821. The orchestration starts an unsandboxed listener on that fixed address and port and proves it is active with a distinct positive-control payload before launching the clean Release app. The service reports socket-creation and connect errno values; the Runner probe launcher requires socket creation to succeed, connect to fail with EPERM or EACCES, the public NSXPC peer PID to match the service-reported PID, AF_UNIX socketpair positive control to succeed, and the live PID to satisfy the pinned Security.framework code requirement and signed identifier/Team ID checks. The listener must record exactly the external positive-control connection and no service connection.

The orchestration additionally queries unified logs after the probe and requires a sandbox denial record matching the exact live XPC service PID and the network-outbound operation. A syscall errno without the correlated OS sandbox record, an inactive listener, a refused/timed-out connection, a listener acceptance from the service, missing PID evidence, or signing identity drift is FAIL/inconclusive—not a denial PASS. This test is intentionally run from the clean probe-enabled Release app after XCTest, before the production Archive comparison.

Scope limit: this is one IPv4 loopback TCP denial probe only. It does not prove IPv6, UDP, DNS, raw sockets, non-loopback egress, child/grandchild inheritance, filesystem/bookmark scope, descriptor hygiene, sandbox behavior for Custom Nodes, lifecycle cleanup, or production ComfyUI execution. The live macOS run is pending. No production capability, entitlement, launch/cancel/stop behavior, Custom Node execution or Driver registration changes; keep all host capabilities fail-closed and VIDEO_DRIVER_NOT_REGISTERED unchanged.


## 11.12.10 — Sandbox reporting log-query correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The first developer-local clean Release IPv4 TCP probe completed XCTest and the probe-enabled Release build successfully. The live XPC service reported a positive PID matching the public NSXPC peer PID, created its TCP socket successfully, and received `EPERM` from `connect()`. The active listener recorded no service connection. However, the harness did not find a PID-correlated sandbox denial record, so the network-isolation assertion correctly failed and no sandbox-attributed denial is accepted.

The previous log query required the event message to contain the literal service executable name. macOS sandbox reporting is exposed through the `com.apple.sandbox.reporting` subsystem, and the violation record may be represented independently of the process-name text assumed by that query. The harness now queries that subsystem explicitly, includes info/debug records, and correlates the denial operation by the exact process PID in the emitted `Sandbox: <process>(<pid>) deny(...) network-outbound` record. On failure it prints a bounded set of relevant sandbox-reporting lines for diagnosis. This does not relax the acceptance condition: the exact PID and `network-outbound` operation must still be present.

This is a source correction only. The v6 result is **not** a network-isolation PASS; rerun the complete macOS orchestration to validate the revised log query. If the record remains absent, preserve the fail-closed result and investigate OS logging visibility/policy rather than treating `EPERM` alone as sandbox proof. Production host capabilities remain fail-closed, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 11.12.11 — v7 sandbox-reporting evidence and unresolved process attribution (LOCAL VALIDATION FAIL; INVESTIGATION REQUIRED)

The developer's v7 clean Release probe completed XCTest and the probe-enabled Release app build. The XPC service PID and public NSXPCConnection.processIdentifier peer PID both equaled 41767; socket creation returned 0, connect returned EPERM, and the active external listener did not receive a service connection.

The revised com.apple.sandbox.reporting query returned a structured kernel-originated log event whose JSON processID is 0 (the logger event's process field, not the denied process). Its message text reports: Sandbox: myagent-backend(41768) deny(1) file-read-data /opt/homebrew/etc/openssl@3/openssl.cnf. That event identifies a different PID and a file-read operation; it is not evidence of the XPC service's network-outbound denial. A later ps query returned no rows because the processes had already exited and provides no lineage evidence.

The harness's exact XPC-PID plus network-outbound requirement is therefore still correct and must remain fail-closed. Do not infer that PID 41768 is a child of PID 41767 merely because the values are adjacent. Investigate the appearance and launch path of myagent-backend during the clean probe, and determine whether Flutter/app initialization starts an unrelated backend process. Then establish independent sandbox attribution for the XPC service's own network syscall. EPERM, listener non-acceptance, the backend file-read event, or a kernel log event with processID: 0 alone cannot qualify network isolation.

This v7 local run is FAIL/inconclusive for network isolation. It does not qualify IPv4 TCP egress, and it did not proceed to the production Archive comparison after the attribution failure. Keep production host capabilities fail-closed, Custom Node execution disabled, and VIDEO_DRIVER_NOT_REGISTERED unchanged.


## 11.12.12 — Live unified-log capture for short-lived XPC sandbox probes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The orchestration now starts a live log stream for the com.apple.sandbox.reporting subsystem before launching the clean probe-enabled Release app. After the probe, it stops the stream, separately queries the persisted unified-log window, and combines both outputs for the same exact XPC service PID plus network-outbound denial check. The cleanup trap stops the live stream on early failure.

This addresses a possible post-hoc log-query blind spot for short-lived processes; it does not presume that such a blind spot caused v7. The v7 event still identifies myagent-backend PID 41768 and file-read-data, not the XPC service PID 41767 and network-outbound. The acceptance condition is unchanged and remains fail-closed. Local bash syntax and macOS log-stream execution are pending. No network-isolation PASS or production capability is implied.


## 11.12.13 — Bounded retry for transient secure-timestamp failures (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The v8 Package Python Backend phase failed during managed CPython signing with "The timestamp service is not available". In v9, Release XCTest succeeded, all managed CPython Mach-O signing steps reached completion, but the final OfflineRuntimeService.xpc re-seal failed with "A timestamp was expected but was not found." A separate copy-only signing experiment later succeeded with and without a secure timestamp using the same Apple Development identity. These observations do not indicate a permanently invalid identity; they are consistent with an intermittent timestamp-authority failure.

Apple Developer Technical Support has documented this exact error in connection with timestamp-server availability and recommended network diagnostics when it recurs: https://developer.apple.com/forums/thread/654794 (reviewed 2026-12-13). This external report supports the retry strategy but does not establish the specific network cause of the local v8/v9 failures.

The managed-runtime signing helper now retries only the recognized timestamp-service errors, for at most three total attempts with bounded 2- and 4-second delays. Release mode continues to pass --timestamp on every signature, including the final XPC bundle re-seal. There is no fallback to --timestamp=none, no ad-hoc identity, and no weakened signature verification. Unrecognized codesign failures return immediately.

Validation status: source committed; local shell syntax, Release packaging, XPC re-seal, strict signature verification and full orchestration rerun are pending. v9 did not reach the live ComfyUI probe. No sandbox network-denial evidence or network-isolation PASS is claimed. Production ComfyUI capabilities remain fail-closed, Custom Node execution remains disabled, and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.

## 11.13 — Universal model-capability template resolution (ADR-144 Batch F)

Every production workflow template MUST declare exact model architecture identifiers, artifact formats and execution modes, in addition to its image/video task, exact node-package dependency closure, parameter schema and output-node contract. The identifiers are sourced from the trusted MYAGENT model inventory; they are not inferred from display names, filename patterns, family-name regular expressions or user-supplied workflow metadata.

The immutable template fingerprint MUST include these compatibility declarations. Runtime selection MUST require exact equality for task, model architecture, artifact format and mode and MUST resolve to exactly one template. No match returns COMFYUI_WORKFLOW_TEMPLATE_NOT_FOUND; multiple matches return COMFYUI_WORKFLOW_TEMPLATE_AMBIGUOUS. Legacy templates without complete compatibility selectors may be retrieved by exact template ID/version for migration and tests, but MUST NOT participate in automatic capability resolution.

This keeps model-family onboarding data-driven: a new compatible architecture is admitted by adding reviewed template and node-package catalog records; it does not require a new ComfyUI engine or a hard-coded family allowlist. This contract does not authorize arbitrary workflow JSON, arbitrary Custom Nodes, unknown artifacts or unreviewed package execution. Production catalog population, Runtime/process lifecycle, API/Driver registration and model-backed acceptance remain separate gates.
## 11.14 — Trusted Local execution mode (ADR-144 Batch F MVP)

The process-supervisor contract now distinguishes `sandboxed` from `trusted_local` execution. The default remains `sandboxed` and continues to require a verified helper, process sandboxing, network-egress denial and exact filesystem-scope enforcement. A caller must explicitly select `trusted_local`; it is accepted only when the injected host separately advertises `trusted_local_execution_supported`.

A Trusted Local attestation MUST report `network_egress_denied=false`, `filesystem_scope_enforced=false` and the literal posture `trusted-local-no-sandbox`. It MUST NOT be interpreted as OS isolation or as satisfying the sandboxed mode. Custom Node execution remains separately gated by `custom_node_execution_supported`; UMRP consent, exact package closure verification, fixed application-owned launch arguments, loopback-only ComfyUI binding, bounded lifecycle and output validation remain mandatory. No arbitrary executable, caller-supplied workflow, URL or command is admitted by this mode.

This increment adds only the explicit supervisor contract and regression tests. It does not yet provide a production Trusted Local process host, connect the host to application bootstrap, or enable image/video Drivers. Trusted Local permits the ComfyUI process and admitted Custom Node code to run with the current user's privileges; outbound network and filesystem access are not OS-restricted. Users must trust the installed Runtime and reviewed package closure before opting in.
## 11.15 — Model-inventory-backed automatic workflow selection (ADR-144 Batch F)

Managed model inventory records may carry a paired `model_architecture` and `artifact_format` declaration. Both fields are optional for legacy inventory records, but they MUST be present together before automatic ComfyUI workflow selection. They are validated as bounded identifiers and included in the resolved managed-reference fingerprint. Non-model artifact records MUST NOT carry model capability metadata.

`ComfyUIWorkflowExecutionService.execute_compatible()` accepts a primary model reference ID, task, execution mode, parameters and managed artifact records. It obtains architecture and artifact format only from the managed model record, requires the selected model reference to appear in the application-owned template graph, and asks the immutable template catalog to resolve exactly one match. It then delegates to the existing exact-version execution path, retaining package-closure verification, live node-schema comparison, managed-file hash verification, graph compilation, bounded execution and output inspection. Callers cannot submit raw workflow graphs or override the model capability declarations.

This increment connects capability-based template selection to the common workflow execution service. It does not populate production model metadata/templates, provide a ComfyUI process host, register image/video Drivers or claim model-backed execution acceptance. Legacy records without architecture/format remain usable only through explicit exact-template execution, not automatic universal resolution.
## 11.16 — Stable managed-model validation error classification

Managed model validation MUST preserve the established `COMFYUI_MODEL_CATEGORY_UNSUPPORTED` error when `model_category` is missing or outside the supported managed ComfyUI namespaces. The paired `model_architecture` / `artifact_format` declaration is validated independently and MUST raise `COMFYUI_MODEL_CAPABILITY_INVALID` for malformed identifiers or incomplete pairs. This keeps pre-existing API/error contracts stable while introducing optional capability metadata.


## 11.18 — Deterministic ComfyUI process launch-plan compilation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`backend/agent/inference/comfyui_process_launch_plan.py` now compiles a reviewed `ComfyUIProcessLaunchSpec` into an immutable, shell-free argv/cwd/loopback-endpoint plan. It binds the exact Runtime version/fingerprint, node-set fingerprint/package IDs, filesystem-scope fingerprint and execution posture. The generated command uses the declared Python executable and exact Runtime `main.py`, maps `comfyui_data_root` to ComfyUI `--base-directory`, maps its input/output namespaces explicitly, binds the server to `127.0.0.1` and a validated port, and uses the existing `--offline`, `--disable-auto-launch` and `--disable-all-custom-nodes` options. Additional model roots are serialized as JSON (a YAML subset) into a deterministic ComfyUI extra-model-paths config with the supported model-category paths.

This compiler does not spawn a process, write the generated config, attest a process incarnation, or establish sandbox/network/filesystem isolation. The `--offline` option is not an OS egress control. Custom Node launch is explicitly rejected until the UMRP-approved inert package closure has a separately verified activation/materialization path into ComfyUI's `custom_nodes` namespace. The native XPC Host remains fail-closed; no image/video Driver or model-backed inference is enabled. Focused local validation is pending.


## 11.19 — Atomic materialization of generated model-path configuration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`backend/agent/inference/comfyui_process_config.py` persists only the compiler-generated extra-model-path configuration. The launch plan now carries the exact managed data root; the writer requires the fixed destination `myagent-extra-model-paths.yaml` directly beneath that root, validates a bounded UTF-8 JSON/YAML-subset object, opens the root directory without following a final-component symlink, verifies the models/input/output namespaces without following symlinks, creates a mode-0600 exclusive temporary file relative to the open directory descriptor, fsyncs it, atomically renames it into place and fsyncs the directory. Existing symlink or non-regular destinations are rejected. A plan with no extra model roots is a no-op.

This writer does not launch ComfyUI, validate the semantic correctness of an installed model, attest process ownership or establish an OS sandbox. The process Host remains fail-closed. Developer-reported local validation passed: 170 focused tests, targeted Ruff and compileall. This evidence validates the writer only, not process launch.


## 11.20 — Versioned native Host launch-plan wire contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now serializes a compiled `ComfyUIProcessLaunchPlan` into a bounded schema-version-2 XPC request. The payload binds the exact Python executable, fixed argument vector, working directory, loopback endpoint, managed data root, Runtime version/fingerprint, node-set fingerprint, filesystem-scope fingerprint, execution mode, package IDs and optional base64-encoded compiler-generated extra-model-path config. The encoded request is capped at 128 KiB; arguments are bounded by count and UTF-8 byte length, and request IDs use a strict token grammar. No caller-supplied workflow JSON, shell string, arbitrary URL or command is represented.

The Swift XPC DTO decodes the same snake_case schema and validates absolute paths, exact loopback endpoint/port agreement, the complete expected ComfyUI CLI argument vector (including exact main.py, data-root and optional config paths), bounded package identifiers and the optional config's base64/decoded JSON-object shape. The XPC service still returns its existing fail-closed unavailable response after decoding; this contract increment does not spawn a process, enable Trusted Local, activate Custom Nodes, or change advertised Host capabilities. Python focused tests, Ruff, compileall, Swift/Xcode build and root diff-check are pending.

## 11.21 — Swift launch-request XCTest fixture aligned with schema v2

The Swift regression fixture constructs the complete schema-v2 request, including the executable, exact fixed CLI argv, working directory, loopback endpoint, managed data root, Runtime version/fingerprints, execution mode, package IDs and optional config field. It also verifies that a port argument inconsistent with the endpoint is rejected. This keeps the test fixture synchronized with the production DTO rather than weakening the DTO's required fields.


## 11.22 — Explicit Trusted Local Host capability posture (schema v2)

The native Host capability DTO is now schema version 2 and separates strict sandboxed process launch from the Trusted Local execution posture. `processLaunchEnabled` remains fail-closed unless helper identity, child App Sandbox, network-egress denial and filesystem-scope enforcement are all asserted. The new `trustedLocalExecutionSupported` capability is valid only when the helper identity is verified and the Host makes no claims of child sandboxing, network-egress denial or filesystem-scope enforcement. Custom Node support still requires one of the two explicit process-launch postures.

The current ComfyUI XPC service advertises neither posture and continues to reject launch/cancel/stop. The DTO distinction is not evidence that an unsandboxed Trusted Local helper exists or that a process can launch. Actual helper packaging, process lifecycle, endpoint readiness, cancellation/reaping and model-backed image/video acceptance remain pending.
