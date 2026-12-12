# ComfyUI Managed Workflow and Node Extension Contract

**Contract ID:** COMFYUI-01
**Status:** Architecture baseline approved; bounded API discovery, typed workflow compilation, managed artifact resolution, socket-schema pinning, immutable catalogs and a filesystem-backed installed-package verifier are source-implemented and have passed focused developer-local source validation. Production package acquisition/installation/isolation and process/API integration remain pending
**Decision:** ADR-146 — General ComfyUI Image/Video and Managed Node Integration
**Related:** ADR-123, ADR-144, ADR-145, UVG-08, UMRMP Runtime contracts

## 1. Purpose and support definition

MYAGENT integrates with ComfyUI as a general local workflow execution engine for image and video generation. The integration is not tied to a fixed list of model families or a single checkpoint format. Model availability is determined from the exact installed ComfyUI build, installed and admitted node packages, model artifacts, workflow requirements, host/runtime capabilities and output contract.

"ComfyUI ecosystem support" means that MYAGENT can discover and represent compatible models/workflows and execute those whose complete dependency and security requirements have been admitted. It does not mean that every upstream model, arbitrary workflow, custom node, accelerator or operating system is automatically executable.

Image and video tasks are separate capability declarations. A node package or workflow supporting image generation does not imply video support, and support for one video mode (T2V, I2V, V2V) does not imply another.

## 2. Architecture and ownership

1. **ComfyUI Runtime:** one exact managed ComfyUI installation and immutable build identity, using existing UMRMP/Runtime lifecycle authorities. No second Runtime registry, installer, trust root, consent store or active pointer.
2. **ComfyUI local API client:** communicates only with the exact MYAGENT-owned local ComfyUI process through a loopback-only authenticated boundary. The client owns bounded submission, queue/status/history observation, cancellation and output retrieval.
3. **Capability inventory:** read-only inventory of the exact ComfyUI build, installed node packages/classes, model artifacts, host target and qualified operations. Inventory is evidence, not executable authority.
4. **Workflow compiler/validator:** converts a typed MYAGENT workflow specification into ComfyUI API prompt graphs. It validates node class, package provenance, schema, links, input values, graph size, model references and output nodes before submission.
5. **Workflow catalog:** application-owned, versioned workflow definitions and reviewed templates. Templates may be composed for multiple models; model-specific requirements are represented as typed capabilities and dependency declarations.
6. **Node extension manager:** resolves, reviews, installs, verifies, inventories, updates and removes exact node-extension packages through a dedicated extension lifecycle integrated with existing managed installation/consent/operation primitives. It must not create a parallel Runtime authority.
7. **Execution Driver:** one application-owned ComfyUI Driver dispatches validated image and video workflows through the existing inference/Driver composition boundaries. It reports exact workflow, model, node, Runtime, host and output provenance.
8. **Output pipeline:** retrieves outputs only from the MYAGENT-owned ComfyUI output namespace, validates regular files and bounded media metadata, then reuses existing image/video inspection and Chat asset lifecycle.

The existing fixed ComfyUI T2I adapter remains unchanged until the new path passes its own local regression and migration gates.

## 3. Trust and extension admission

A Custom Node is executable third-party code. A repository URL, README, popularity score, ComfyUI Manager listing, model metadata or successful import is not proof of trust.

Every admitted extension MUST have:
- canonical source repository and immutable commit/release identity;
- an application-reviewed package manifest and exact file inventory;
- license and provenance metadata;
- a pinned dependency closure with hashes and supported Python/ABI/platform constraints;
- declared node class names and input/output schemas;
- declared model/artifact requirements and network/filesystem/process capabilities;
- explicit policy status (reviewed/approved, blocked, revoked) and review evidence;
- a deterministic package fingerprint and install record.

Installation MUST:
- require explicit user approval bound to the exact candidate fingerprint and dependency closure;
- acquire only exact approved artifacts into private staging with size, digest and path checks;
- install only prebuilt, hash-verified wheels/packages from the resolved offline closure; source distributions, arbitrary install scripts, shell commands and unbounded dependency resolution are prohibited;
- use an extension-specific isolated environment/package root, not the application Python environment or system Python;
- publish atomically only after package, node-schema and Runtime probes succeed;
- preserve rollback/removal and operation cleanup semantics;
- never implicitly install model weights when installing the Runtime or node extension.

Unknown, mutable, unreviewed, revoked or incomplete extensions remain unavailable. No automatic execution of arbitrary custom nodes is permitted.

## 4. Workflow trust and validation

- The MYAGENT API accepts a typed workflow specification or a reference to an admitted workflow template, not raw executable ComfyUI prompt JSON.
- Imported workflow JSON is untrusted data. It may be parsed for display/migration, but cannot be submitted until every node and edge maps to an admitted node schema and passes the compiler.
- Node class names must resolve to exact admitted package identities and versions. Unknown nodes, dynamic class loading, scripts, command nodes, arbitrary Python, arbitrary URL fetches and unapproved file/path inputs are rejected.
- Graph validation enforces node/edge count, depth, input/output size, allowed links, type compatibility, cycles where unsupported, model references, output nodes, deadlines and resource limits.
- The compiler produces a canonical graph and deterministic fingerprint. Dispatch binds user confirmation to the exact graph, model manifest, node package set and Runtime fingerprint; any drift requires renewed preflight.
- MYAGENT-owned templates are versioned and reviewed. Workflow composition is capability-driven; model family names alone do not authorize a graph.

## 5. Process and API security

- ComfyUI binds to loopback only. The MYAGENT-owned process uses an unguessable per-session credential or equivalent authenticated local channel; no unauthenticated LAN exposure.
- The client rejects non-loopback destinations, redirects, external URLs, caller-selected endpoints and path-like output references.
- Inference execution has explicit queue, concurrency, timeout, cancellation, output byte, pixel/frame/duration and resource bounds.
- Network egress is disabled during workflow execution unless a separately reviewed capability explicitly requires it; default policy is no egress.
- The ComfyUI worker and custom-node environment are isolated from Backend secrets, application source, user home and unrelated workspace files. They receive only approved model inputs, temporary staging and output directories.
- OS-level process/resource isolation and cleanup are mandatory. If the declared host cannot enforce the required isolation, execution fails closed rather than treating a Python subprocess as a security sandbox.
- Logs contain stable reason codes and sanitized diagnostics, never credentials or secret environment values.

## 6. Lifecycle and observability

The lifecycle is: discover candidate → resolve exact source and dependency closure → review → explicit consent → acquire to private staging → verify → install in isolated environment → run bounded probes → publish immutable record → capability inventory → workflow preflight → user confirmation → one-shot dispatch → progress/status → cancellation or completion → output inspection → asset publication → cleanup.

Every stage is observable and idempotent where applicable. Cancellation, timeout, process exit, server restart, duplicate request, partial install and cleanup races have explicit terminal states. No silent retry to another workflow, Driver, model, Runtime or remote service is allowed.

## 7. Capability and readiness model

Readiness is computed from the exact tuple:
- ComfyUI build/version/source fingerprint;
- host OS/architecture/Python ABI/compute target;
- exact model identity, revision, artifact manifest and task;
- exact node package IDs, versions, fingerprints and declared capabilities;
- workflow template/compiler version and canonical graph fingerprint;
- output contract and resource policy.

The inventory distinguishes discovered, dependency-missing, blocked-by-policy, installable, awaiting-consent, installed, probe-failed, workflow-incompatible, ready-for-preflight, confirmed, executing, completed and failed. "Ready" is never inferred from a model filename or a node's presence alone.

## 8. Output and provenance

Image and video outputs are validated independently. Video validation includes container, codec, dimensions, frame count, FPS, duration, stream metadata and bounded decoded-frame inspection where supported. Output files must be regular non-symlink files inside the request-owned staging root and within byte/resource limits.

The result binds exact model/artifact, workflow fingerprint, node package fingerprints, ComfyUI Runtime build, host target, execution ID, output inspection and request/conversation asset ownership. Unverifiable provenance or malformed media blocks publication.

## 9. Required security and regression tests

Tests MUST cover:
- unknown, revoked, mutable and version-drifted node packages;
- dependency closure/hash/ABI mismatch and source-distribution rejection;
- path traversal, symlink escape, archive bombs and duplicate files;
- unapproved node classes, forged schemas, graph/link/type violations and oversized graphs;
- external URL, redirect, non-loopback API target and authentication failure;
- arbitrary scripts, command nodes, Python imports and environment leakage;
- output path substitution, malformed/oversized image/video and metadata mismatch;
- concurrency, duplicate submission, cancellation, timeout, server crash and cleanup races;
- exact fingerprint drift between preflight and dispatch;
- regression preservation of current T2I, Wan and CogVideoX paths.

## 10. Acceptance gates

1. Contract and architecture review.
2. Runtime and node-extension source/provenance/installability audit for the first host target.
3. Isolated extension lifecycle implementation and adversarial tests.
4. ComfyUI local API client, lifecycle and capability inventory.
5. Typed workflow compiler/catalog and image Driver.
6. Video Driver and media inspection integration.
7. Provider/readiness/preflight/Chat integration.
8. Developer-local focused Backend/Ruff/compileall/diff validation.
9. Exact model-backed image and video runs, decoded-frame visual review, resource/process evidence and provenance acceptance.

No stage is accepted from source presence alone. Until the relevant gates pass, ComfyUI image/video capabilities remain explicitly unavailable or partial; the legacy T2I adapter remains the only existing ComfyUI execution path.


## 11. Upstream ComfyUI interface and startup-policy audit (2026-12-12)

The current official ComfyUI server documentation/source identifies these integration surfaces:
- `POST /prompt` submits and validates a prompt graph, returning a `prompt_id` or validation errors.
- `GET /queue`, `GET /history/{prompt_id}` and `GET /object_info` provide execution state, terminal outputs and installed node schemas.
- `GET /system_stats` provides runtime/device diagnostics.
- `POST /interrupt` requests cancellation of the running workflow.
- `/ws` provides status, execution, progress and node-event messages.

The implementation must pin the exact ComfyUI build and qualify the precise route/schema versions before use; this list is an upstream discovery baseline, not a substitute for immutable source pinning or local API tests.

The current ComfyUI startup flags include `--disable-all-custom-nodes` and `--whitelist-custom-nodes FOLDER...`. The managed Runtime must start with all external nodes disabled and pass only exact application-generated package folder names in the whitelist. The folder name is not itself proof of trust; it must map to an admitted immutable extension record.

ComfyUI's startup path may execute a Custom Node's `prestartup_script.py` before normal node registration when that package is whitelisted. Therefore a node package containing prestartup scripts is blocked by default. Admission of such a package requires a separately reviewed, exact script inventory and explicit capability/risk policy; it must never be implicitly enabled by the folder whitelist. The same rule applies to arbitrary subprocess, dynamic import, network, filesystem and package-install behavior inside extension code: Python imports are code execution, not a sandbox.

**Upstream references (consulted 2026-12-12):**
- https://github.com/Comfy-Org/docs/blob/main/development/comfyui-server/comms_routes.mdx
- https://github.com/Comfy-Org/docs/blob/main/development/comfyui-server/startup-flags.mdx
- https://github.com/Comfy-Org/ComfyUI/blob/master/main.py
- https://github.com/Comfy-Org/ComfyUI/blob/master/nodes.py



## 11.1 Upstream authentication and host-isolation audit (2026-12-12)

The current upstream security and implementation sources add constraints that are stronger than a loopback-only URL check:

- ComfyUI's published security policy states that anyone who can reach the ComfyUI URL is trusted under its local-server threat model, and explicitly treats Custom Nodes as arbitrary Python code. Loopback binding is a network-exposure default, not MYAGENT caller authentication.
- In the audited `server.py`, the default origin middleware checks cross-site request metadata and Host/Origin consistency to mitigate browser-originated local requests. This is an origin/CSRF defense, not a per-client authenticated API credential. CORS response headers are likewise not authentication. MYAGENT MUST add and verify its own unguessable process/session credential or an equivalent authenticated IPC boundary for HTTP and WebSocket traffic.
- `comfy/cli_args.py` defaults `--listen` to `127.0.0.1`; supplying `--listen` without an address changes the bind to `0.0.0.0,::`. MYAGENT MUST pass an explicit numeric loopback bind and verify the actual listening socket after startup.
- The upstream `--offline` option applies browser Content-Security-Policy restrictions and disables Partner Nodes; it is not an OS network-egress sandbox for Python code running inside the ComfyUI process. It MUST NOT be accepted as proof of server-side network denial.
- `--disable-all-custom-nodes` with no whitelist skips external Custom Nodes. When a package is whitelisted, upstream `main.py` may execute its `prestartup_script.py` before normal node registration. A whitelist is therefore an admission selector, not a sandbox. Packages containing prestartup scripts remain blocked unless their exact script inventory and risk policy are separately reviewed.
- Apple documents that an `NSTask`/subprocess launched by a sandboxed app inherits the parent's App Sandbox; a helper requiring different entitlements should be an XPC service or helper app. App Sandbox can constrain filesystem/network capabilities, but the repository still records Darwin hard per-process memory isolation as OPEN under ADR-104. Apple's `os_proc_available_memory()` reports advisory remaining memory, not an enforceable limit.
- The existing MYAGENT Wasmtime sandbox is specifically for signed WebAssembly modules: it rejects host imports and enforces Wasmtime memory/fuel/epoch limits. It does not sandbox Python Custom Nodes and cannot be reused as evidence of Python process isolation.

**Implementation consequence:** do not launch or import Custom Nodes, even from a whitelisted package, on macOS until a dedicated helper/XPC process boundary has an independently reviewed entitlement profile, file/IPC allowlist, network-denial proof, enforceable resource limits, process-tree cleanup and adversarial acceptance. A plain Python subprocess, ComfyUI whitelist, `--offline`, loopback binding or the existing Wasmtime host does not satisfy this gate. Keep all Custom Node execution and ComfyUI Driver registration fail-closed.

### UMRP lifecycle mapping audit

- Existing candidate review/consent is server-owned and one-use: approval is bound to the exact candidate identity, has a short TTL, is revalidated before consumption, and is not blanket/startup authorization. The current signed acquisition configuration/release trust/replay inputs remain fail-closed where not provisioned.
- `RuntimeInstallOperationManager` provides the durable operation/progress/cancellation primitive and prevents overlapping active installs; after Backend restart it marks non-terminal operations interrupted rather than replaying installer side effects.
- `RuntimeManifestV2Installer` installs only supported, trusted Runtime candidate strategies and publishes the verified Runtime dependency closure through the existing atomic Runtime Registry. The normal result is installed-but-inactive; activation/rollback is owned by `RuntimeActivationController` and the existing activation contracts. It is not a generic arbitrary Python package installer.
- The ComfyUI package verifier measures exact files against approved node-package catalog records, but it does not acquire, install, import or execute them. The current node-package store and package identities are not Runtime Registry records.
- The existing Runtime Extension Host's concrete sandbox is Wasmtime/WebAssembly-only. Its durable Extension consent/revocation state and signed WASM package contract do not automatically authorize Python Custom Nodes.

**Unresolved integration design before installer code:** define one UMRP-owned review/consent/operation bridge for an exact ComfyUI Runtime + node dependency closure, while keeping node-package identity/inventory distinct from Runtime Registry identity. Do not encode each Python node package as a fake Runtime record, introduce another trust root/consent journal, or route arbitrary wheel/source installation through the generic Runtime installer. The bridge must state which existing store owns immutable package publication, rollback/removal, operation recovery and exact Runtime-to-node-set binding.

**Upstream sources consulted (2026-12-12):**
- https://github.com/Comfy-Org/ComfyUI/security
- https://github.com/Comfy-Org/ComfyUI/blob/master/server.py
- https://github.com/Comfy-Org/ComfyUI/blob/master/comfy/cli_args.py
- https://github.com/Comfy-Org/docs/blob/main/development/comfyui-server/startup-flags.mdx
- https://github.com/Comfy-Org/ComfyUI/blob/master/main.py
- https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox
- https://developer.apple.com/documentation/foundation/process
- https://developer.apple.com/documentation/os/os_proc_available_memory
- https://developer.apple.com/documentation/security/discovering-and-diagnosing-app-sandbox-violations


## 11.2 UMRP Runtime-to-node-set measured identity binding (SOURCE COMMITTED; LOCAL VALIDATION PASS)

The new pure-domain module `backend/agent/inference/comfyui_umrp_binding.py` introduces `ComfyUIRuntimeNodeSetBinding.resolve()`. It joins one exact trust-verified `RuntimeCatalogCandidate` to an application-reviewed `ComfyUINodeAdmissionCatalog` and the verifier-measured installed package identities.

The binding requires the caller to supply the application-composed expected ComfyUI Runtime ID. It verifies the Runtime candidate's signed Manifest identity, candidate fingerprint, pinned version, complete review metadata, exact target, root package and required probe policies. It independently walks the requested node-package roots through the complete declared dependency graph, rejects missing/unapproved packages, version/fingerprint drift and cycles, and requires the measured installed identity map to equal that exact closure with no extras.

The deterministic binding fingerprint includes:
- exact Runtime ID/version/target, candidate fingerprint, Manifest sequence and digest;
- exact node admission catalog ID/version/fingerprint (including review/revocation evidence);
- exact sorted node-package IDs, versions and package fingerprints.

The binding keeps Runtime identity and node-package identity in separate typed fields. It does not create Runtime Registry records for node packages. This increment is a post-install measured-inventory identity check; it cannot by itself form a pre-install consent review because the exact package files do not exist locally until after acquisition and installation. Its local validation passed on revision `e561e6ead7c8399bfa78b86da35a98c293edc857` (92 focused ComfyUI tests, Ruff, compileall and root diff-check).

**Explicit non-goals:** this source increment does not create or persist consent, add an HTTP endpoint, acquire or install archives/wheels, publish package directories, start a process, activate a Runtime, or import/execute Custom Nodes. It is an identity-binding primitive for the future UMRP-owned review/operation bridge, not that complete bridge. The macOS helper/XPC isolation gate remains open, and ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

Focused tests: `backend/tests/test_comfyui_umrp_binding.py`. Developer-local validation passed on revision `e561e6ead7c8399bfa78b86da35a98c293edc857`; evidence is recorded in `docs/history/VALIDATION_LOG.md`.



## 11.3 Pre-install package-set plan binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The post-install measured binding above cannot be used to review consent for packages that have not yet been acquired. The new `ComfyUINodeAdmissionCatalog.resolve_package_set()` creates a separate immutable `ComfyUINodePackageSetPlan` before local package files exist. The plan resolves the complete recursive dependency closure from application-owned approved records, rejects missing/unapproved dependencies, fingerprint/version drift, cycles, duplicate roots and closure overflow, and fingerprints the catalog identity/revision, canonical root IDs and exact package IDs/versions/fingerprints.

`ComfyUIRuntimeNodeSetPlanBinding.resolve()` binds that pre-install plan to one exact trust-verified, version-pinned ComfyUI `RuntimeCatalogCandidate`, including target, candidate fingerprint and signed Manifest sequence/digest. Its `verify_installed_packages()` method later requires the verifier-measured installed inventory to equal the reviewed plan exactly. The existing `resolve_for_template()` compiler-admission projection now consumes the same recursive closure plan, so transitive dependencies are required consistently during both package planning and post-install schema admission. This separates the pre-consent desired package closure from post-install filesystem evidence without weakening either identity.

**Boundary:** this is still a deterministic identity primitive. It does not acquire package bytes, create a consent session, persist approval, start a durable operation, install or publish package directories, activate a Runtime, start ComfyUI, or import/execute Python. The existing generic Runtime installer remains limited to its supported signed Runtime strategies. The next integration must bind this plan to the existing one-time UMRP review/decision and durable operation authorities, and separately define package acquisition/publication/rollback ownership. No parallel consent journal or Runtime Registry is allowed. The macOS Helper/XPC isolation gate remains mandatory before Python execution; `VIDEO_DRIVER_NOT_REGISTERED` remains.

Focused regressions were added to `backend/tests/test_comfyui_umrp_binding.py`. Developer-local validation is pending; no PASS is claimed.



## 12. Implementation increment 1 — read-only API discovery (SOURCE COMMITTED; VALIDATION PENDING)

Added `backend/agent/inference/comfyui_api_client.py` with `ComfyUIReadOnlyApiClient`. This is deliberately a read-only foundation, not the ComfyUI execution Driver:
- Accepts only explicit HTTP URLs with a numeric IPv4/IPv6 loopback address and a valid explicit port. Hostnames, non-loopback addresses, HTTPS, credentials, paths, query strings and fragments are rejected.
- Uses an owned `httpx.AsyncClient` with `trust_env=False`, redirects disabled, bounded timeout and connection limits unless a trusted test/composition client is injected.
- Allows only GET requests to fixed metadata routes: `/object_info`, `/system_stats`, `/queue` and one validated `/history/{prompt_id}`.
- Enforces a 16 MiB response ceiling using both Content-Length preflight and streamed-byte accounting, plus bounded concurrent requests.
- Parses the advertised node inventory into immutable descriptors with bounded class/input/output counts and strict field validation. The result is discovery metadata only; it is not a node allowlist, workflow authorization or readiness proof.
- Rejects redirects, non-200 responses, malformed JSON, invalid endpoint envelopes, path injection and use after close.

Focused source regressions were added in `backend/tests/test_comfyui_api_client.py` for endpoint validation, schema parsing, fixed paths, response bounds, redirects, malformed responses and lifecycle behavior.

**Explicitly not implemented in this increment:** ComfyUI process ownership/startup, Runtime provisioning, server-side authentication/isolation, capability-to-model mapping, workflow compiler, prompt submission, WebSocket progress, cancellation/dispatch, output retrieval/inspection, Custom Node installation/admission, image/video Driver registration and Chat/API integration. The legacy ComfyUI T2I adapter is unchanged. The new client must not be used against a user-selected or remote endpoint; its production composition remains pending the app-owned process and local security boundary.

**Validation:** Developer-reported local validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 focused ComfyUI tests passed; scoped Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. The latest socket-schema increment is not included in that run. No PASS is claimed for the later socket-schema increment.


## 13. Implementation increment 2 — typed workflow compiler (SOURCE COMMITTED; VALIDATION PENDING)

Added `backend/agent/inference/comfyui_workflow_compiler.py` and focused regressions in `backend/tests/test_comfyui_workflow_compiler.py`.

The discovery projection retains each required/optional input socket's declared ComfyUI type, canonical bounded configuration metadata and complete ordered COMBO option set, as well as output socket types. The compiler accepts an engine-neutral typed specification, the current read-only inventory, and a separate application-owned `ComfyUIAdmittedNode` map. It rejects any node without a matching admission record and requires exact discovered/admitted required/optional socket names, types and canonical schemas, output types and output-node flag agreement. Every node must explicitly admit the requested `image` or `video` task.

Graph checks include:
- required/unknown input rejection; bounded node, input, edge, literal and serialized graph sizes;
- scalar type validation plus admitted COMBO membership and numeric min/max/step enforcement;
- explicit node-output links with output-index and socket-type compatibility checks;
- missing node/link, invalid output node and cycle rejection;
- deterministic canonical graph fingerprint bound to the sorted package fingerprints and verified managed-artifact fingerprint;
- fresh API prompt graph materialization so callers cannot mutate the compiled object.

**Path boundary:** admission records explicitly mark path-bearing input socket names whose discovered socket type is `STRING` or `COMBO`. Such inputs accept only an opaque `ComfyUIManagedReference` and a typed `ComfyUIResolvedManagedReferences` value emitted by `ComfyUIManagedArtifactResolver`; caller-provided dictionaries and raw strings are rejected. For COMBO model selectors, the verified namespace-relative filename must also be an exact member of the admitted live option set. The resolver consumes exact records from a trusted application inventory (it does not create or authenticate that inventory), opens every path component with no-follow directory/file descriptors, verifies regular-file status, exact size and SHA-256, and returns only namespace-relative ComfyUI filenames. The compiler binds the resolver's canonical artifact fingerprint into the compiled workflow fingerprint. This resolver source increment is not yet wired to a production MYAGENT inventory/operation authority.

The compiler never consumes caller-supplied ComfyUI prompt JSON, never treats `/object_info` discovery as node authorization, and never submits or executes the compiled graph. The admission map is an internal trusted input; a production extension admission/catalog service and workflow-template catalog are not implemented yet.

**Still not implemented:** process lifecycle/authenticated local API boundary, trusted node-admission source and managed-reference inventory authority, versioned workflow catalog, prompt submission/queue lifecycle, WebSocket progress, cancellation, output retrieval/inspection, extension installation/isolation, image/video Driver registration and Chat/API integration. Existing T2I/Wan/CogVideoX paths are unchanged.

**Validation:** Developer-reported local validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 focused ComfyUI tests passed; scoped Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. The latest socket-schema increment is not included in that run. No PASS is claimed for the later socket-schema increment.


### Compiler path-boundary clarification

The managed-reference kinds also include application-generated `output_prefix` references so output-node filename prefixes can be bound to a MYAGENT-owned output namespace rather than supplied as arbitrary paths. Literal strings beginning with a URI/path scheme are rejected even when leading whitespace is present. The filesystem resolver now checks actual containment, no-follow traversal, regular-file identity, size and digest before producing the typed mapping; its trusted inventory source and production composition remain unimplemented.


### Compiler signature and value-validation boundary

The socket-schema hardening increment now retains and compares canonical per-input configuration JSON, including numeric min/max/step/default metadata and the full ordered COMBO option set. The compiler enforces numeric bounds and step alignment and rejects COMBO values outside the admitted options. Schema configuration is included in a node-schema fingerprint bound into the canonical workflow fingerprint. Unknown bounded JSON metadata is preserved rather than silently discarded. Socket types that require graph links still reject scalar literals. Final ComfyUI prompt validation remains mandatory before any future submission; this source increment still does not submit graphs.


## 14. Implementation increment 3 — managed artifact filesystem boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_artifact_resolver.py` and focused security regressions in `backend/tests/test_comfyui_artifact_resolver.py`. The resolver consumes an exact reference tuple plus matching trusted inventory records; it is not an inventory, provenance authority, installer or filesystem mutation service.

The initial managed namespaces are deliberately bounded:
- `model`: regular files below `models/<allowlisted-category>/`; initial categories are checkpoints, diffusion_models, unet, text_encoders, clip, vae, loras, controlnet, upscale_models and embeddings.
- `input_asset`, `mask_asset`, `video_asset`: regular files below the MYAGENT-owned `input/` namespace.
- `output_prefix`: one safe filename component in an existing empty request-owned `output/` namespace. Nested prefixes and pre-populated output directories are rejected to avoid path substitution and stale-output ambiguity.

All file-backed records require exact positive size and SHA-256 metadata. The resolver opens the base/namespace/relative directory chain with `O_NOFOLLOW` and directory file descriptors, opens the final file with `O_NOFOLLOW | O_NONBLOCK`, rejects non-regular files, checks size before hashing, hashes through the opened descriptor, and compares device/inode/link-count/size/mtime before and after reading, and rejects files with more than one hard link. Reference count, per-file bytes and aggregate bytes are bounded. A missing requested reference or a record whose embedded reference does not match its key fails with `COMFYUI_MANAGED_REFERENCE_UNRESOLVED`; duplicate/malformed reference tuples and unrelated extra inventory entries fail with `COMFYUI_MANAGED_REFERENCE_SET_INVALID`. Symlinks are identified with no-follow metadata inspection at each path component and are still opened only through descriptor-relative `O_NOFOLLOW` operations; this preserves `COMFYUI_MANAGED_ARTIFACT_SYMLINK_REJECTED` across platform-specific `ELOOP`/`ENOTDIR` behavior. Traversal, hard links, special files, digest/size drift and output namespace contamination continue to fail closed.

The compiler now accepts only the immutable typed resolver result rather than an arbitrary mapping, and requires the resolved reference-key set to match the exact references used by the workflow (unused or missing references are rejected). Its canonical fingerprint includes the resolver's artifact fingerprint, which binds the namespace root, reference identity, category, relative path, size and digest. The graph materializer still emits only relative ComfyUI names.

**Important trust boundary:** record provenance remains the responsibility of a future MYAGENT-owned request/model artifact inventory. This implementation does not make caller-authored records trusted, create directories, copy files, install model weights, start ComfyUI, submit prompts, or register a Driver. The output namespace must be unique and empty for the request before preflight; process isolation and exclusive ownership remain requirements of the future lifecycle.

**Validation:** Developer-reported local validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 focused ComfyUI tests passed; scoped Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. The latest socket-schema increment is not included in that run. This validates the API/compiler/resolver increments present on the parent revision; it does not validate increment 4. Legacy T2I, Wan and CogVideoX paths remain unchanged.


## 15. Implementation increment 4 — complete bounded input socket schema pinning (SOURCE COMMITTED; VALIDATION PENDING)

Updated `backend/agent/inference/comfyui_api_client.py` to retain a canonical, bounded JSON schema for every required and optional input socket. The projection supports ComfyUI's string socket declarations and ordered list-valued COMBO declarations, preserves the complete option list and configuration metadata, and rejects malformed, oversized, non-finite or internally inconsistent metadata. Numeric `INT`/`FLOAT` constraints validate min/max/step and defaults; COMBO defaults must belong to the declared option set.

Updated `backend/agent/inference/comfyui_workflow_compiler.py` so application-owned admission records pin the exact canonical input schemas. Live schema drift in defaults, numeric constraints, COMBO choices or other retained configuration now fails with `COMFYUI_NODE_SCHEMA_DRIFT`. Workflow literals are checked against the admitted numeric bounds/step and exact COMBO options. Per-node admission/schema fingerprints (including package identity/version, task declarations, path-bearing input declarations and socket configuration) are included in the canonical workflow fingerprint, in addition to package and managed-artifact fingerprints.

Focused regressions were added for schema projection, malformed metadata, numeric bounds/step, COMBO membership and configuration drift in:
- `backend/tests/test_comfyui_api_client.py`
- `backend/tests/test_comfyui_workflow_compiler.py`

This remains a discovery/compiler hardening increment only. It does not establish a trusted production node-admission catalog, workflow-template catalog, ComfyUI process owner, authenticated submission boundary, extension installer/isolation, output inspection or image/video Driver. The legacy T2I adapter and Wan/CogVideoX paths remain unchanged. ComfyUI video remains unavailable; no Driver is registered.

**Validation:** Developer-reported local validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea` passed the then-current 46 focused ComfyUI tests, Ruff, targeted compileall and root diff-check. The new socket-schema implementation and its added regressions have not yet been run locally. No PASS is claimed for this increment.


### Managed COMBO path-input clarification

Some ComfyUI model loaders expose model filenames as list-valued COMBO sockets rather than STRING sockets. The compiler therefore permits an admission record to mark a STRING or COMBO socket as path-bearing. The value still must originate from the managed artifact resolver; for COMBO sockets, the resolved filename must exactly match one of the admitted options. A model file not exposed by the exact live/admitted combo schema remains unresolved and cannot be dispatched.


## 16. Implementation increment 5 — immutable node-admission and workflow-template catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_catalog.py` and 19 focused regressions in `backend/tests/test_comfyui_catalog.py`.

The node-package admission model binds:
- exact package ID/version, HTTPS source repository, immutable 40/64-character source revision, license and provenance URL;
- an exact sorted file inventory with relative paths, sizes and SHA-256 values;
- exact pinned dependency identities/fingerprints and a canonical dependency-closure fingerprint;
- declared capabilities, reviewed node-class input/output schemas, task declarations and path-bearing input declarations;
- review status/evidence and explicit prestartup-script inventory.

Package identity fingerprints bind source, license/provenance, file inventory, dependency closure, capabilities and node schemas. Review/revocation state is kept in the catalog fingerprint rather than changing the installed package identity. An approved record is rejected if it contains a `prestartup_script.py` or declares capabilities outside the initial bounded policy. Path traversal, duplicate file/dependency/class records, malformed identities and incomplete review metadata fail closed.

The node catalog resolves only the exact package set required by a template. The caller must provide a measured installed-package identity map whose keys, versions and fingerprints exactly match the node packages and their complete pinned dependency closure. Only approved package records are projected to compiler admissions, and every selected class must match the current live `/object_info` schema exactly. This map is a future verified-inventory input: no production installed-package inventory or file-tree verifier is wired by this increment.

The workflow-template catalog is application-owned and versioned. Templates define typed graph nodes, exact node-package requirements, named required parameters, managed references/typed links and output nodes. Instantiation rejects missing or extra parameters and emits a `ComfyUIWorkflowSpec` carrying the immutable template fingerprint. A composed `ComfyUIWorkflowCatalog` resolves the template and exact installed node/dependency identities together; its combined fingerprint binds both catalog versions and review/revocation state into the spec. The compiler includes both template and combined catalog fingerprints in the canonical workflow fingerprint, so template, admission-policy or catalog revision drift changes the compiled identity.

**Important limits:** no production node-package records or workflow templates are populated by this increment; test records are synthetic fixtures only. No package is installed, no Python Custom Node is imported or executed, no trust root/consent/installer/process owner is added, and no catalog metadata attests a running ComfyUI process. The existing UMRMP Runtime authorities remain the only Runtime trust/install lifecycle. A future MYAGENT-owned package verifier, signed/reviewed source policy, isolated extension lifecycle and process-level sandbox are still required before any Custom Node can execute. No ComfyUI image/video Driver is registered; video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.

**Validation:** developer-local validation of this increment is pending. The immediately preceding revision `136f72400cdbdcb9ea038627cb034b10b37e57e4` passed 49 focused ComfyUI tests, scoped Ruff, targeted compileall and root diff-check; that evidence does not include increment 5. The new catalog suite adds 19 tests, so the expected focused ComfyUI suite size is 68 tests.


## 15. Implementation increment 6 — verified installed node-package inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_package_verifier.py` and focused regressions in `backend/tests/test_comfyui_package_verifier.py`. The verifier measures package trees beneath one configured MYAGENT-owned package-store root and returns `ComfyUIInstalledNodePackageIdentity` values compatible with `ComfyUINodeAdmissionCatalog.resolve_for_template()`.

The verifier resolves the exact approved dependency closure from the application-owned admission catalog and applies an aggregate 8 GiB byte ceiling across that closure. Every dependency must have its own approved catalog record whose version and immutable fingerprint exactly match the parent dependency declaration. It rejects missing/unapproved dependencies and cycles. For each package it opens the package directory and every descendant directory/file descriptor-relatively with `O_NOFOLLOW`; it rejects symlinks, non-regular files, hard links, unexpected or missing entries, size drift and SHA-256 mismatch. It rechecks opened object identity and metadata after reads to detect replacement or concurrent mutation. Package IDs are single directory components beneath the configured root; callers cannot supply arbitrary package paths.

This is an inventory measurement boundary only. It does not install, import, execute, activate or sandbox Custom Nodes; it does not attest process isolation, explicit consent, Runtime qualification or a running ComfyUI process. The verifier's output is evidence for catalog resolution, not permission to execute a package. Developer-local tests, Ruff, compileall and root diff-check are pending on the new source HEAD; no PASS is claimed.


## ADR-144 Batch F — execution transport increment

The bounded execution transport is implemented in `backend/agent/inference/comfyui_execution_api.py`. It accepts compiler-produced workflow graphs only, requires a MYAGENT process-ownership predicate, restricts API traffic to numeric loopback and a fixed endpoint set, serializes submissions, bounds payloads and outputs, binds results to declared output nodes, and verifies output paths, media signatures and digests. This transport does not itself own the ComfyUI process, install or sandbox Custom Nodes, qualify model families, or register image/video Drivers. Local validation is pending; see `docs/history/COMFYUI_BATCH_F_EXECUTION_API_INCREMENT_2026-12-12.md`.


### Execution transport hardening

The transport requires a shared process-level `asyncio.Lock` supplied by the ComfyUI process owner. Every caller targeting the same process must share this lease; this prevents the process-global interrupt endpoint from racing concurrent MYAGENT jobs. A single end-to-end deadline covers submission, history polling and output retrieval. Cancellation, timeout and post-submission failures attempt bounded process interruption. Completed unsuccessful prompt histories fail immediately rather than being polled until timeout. The transport validates the exact output-node identity set before dispatch. These changes are source-committed; local validation remains pending.


## ADR-144 Batch F — model-family-neutral execution composition

`backend/agent/inference/comfyui_workflow_execution.py` composes the existing template/node admission catalog, measured installed-package verifier, live read-only node inventory, managed-artifact resolver, typed compiler and bounded execution API. A caller selects only an exact application-owned template ID/version; the caller cannot submit raw workflow JSON. The service revalidates package closure, live node socket schemas and managed artifact records before compiling, and checks output-node identity plus image/video output kind after execution. This is a shared image/video workflow execution layer, not a production support claim: family templates and package records remain application-reviewed inputs, and process supervision/isolation, UMRP installation, Driver/API/Chat integration and local/model-backed validation remain separate pending work.
