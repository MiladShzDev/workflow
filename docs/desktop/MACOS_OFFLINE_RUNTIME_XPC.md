## 2026-12-07 — Correct Worker signing metadata API usage (SOURCE COMMITTED; BUILD VALIDATION PENDING)

The first Team ID metadata implementation did not compile: `SecCodeCopySelf` returns `SecCode`, while the Swift-imported `SecCodeCopySigningInformation` API requires `SecStaticCode`. Corrected the Worker to create a static code object for its own executable URL using `SecStaticCodeCreateWithPath`, then read signing information from that object. The validated Team ID extraction and strict Service-parent requirement remain unchanged.

Correction commit: `3291bf388e9f768480c46c7b1c6c89abdb2be59c`. The developer's reported build failure is addressed in source, but the corrected macOS build has not yet been run. Live Diffusers installation remains unverified.

## 2026-12-07 — Read Worker Team ID from code-signing metadata (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The live Diffusers 0.43.0 install now reports `worker_service_parent_invalid`. The Worker previously obtained its Team ID using `SecTaskCopyValueForEntitlement("com.apple.developer.team-identifier")`, even though the Worker entitlement source declares only App Sandbox and sandbox inheritance. This made the parent trust check depend on an entitlement lookup rather than the Worker executable's signed identity.

The Worker now obtains its own running `SecCode` object with `SecCodeCopySelf`, reads signing information using `SecCodeCopySigningInformation`, and accepts only a syntactically valid 10-character Team ID from the signing metadata. The existing parent PID lookup, strict code-signature validation, exact Service bundle identifier, Team ID requirement, sandbox and network checks remain unchanged. Added a pure protocol helper and regression coverage for valid, absent, malformed and non-string Team ID metadata.

Source commits: Worker `993f9c46aa729376dd7186be033be9e883a7ef48`; protocol `40ef026389ff80db972068a9c0ce5f6ee06e0f69`; RunnerTests `49e50959c24f2acb7a009df9ec742d18fefcf98d`.

Local macOS build, RunnerTests, signed XPC execution and live Diffusers 0.43.0 retry are pending. This change does not claim the installation is fixed or successful.
## 2026-12-07 — Fix Worker stdin EOF handling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A live Diffusers 0.43.0 install reached `create_environment` and reported `worker_execution_request_invalid`. Source inspection identified a deterministic EOF-handling defect: `FileHandle.read(upToCount:)` returns nil at EOF, but the Worker input reader treated nil as an immediate read failure, discarding bytes already received from the Service pipe. The Worker now uses a bounded collector that treats nil/empty data as EOF, preserves the accumulated request bytes, rejects empty/oversized input, and still fails closed on read errors. Added regression tests for multi-chunk input followed by EOF, empty input, and oversized input.

No protocol validation or security boundary was relaxed. macOS RunnerTests and a live Diffusers retry remain pending.

## 2026-12-07 — Preserve fixed Worker process exit categories (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A live Diffusers 0.43.0 install failed during `create_environment` with `worker_process_nonzero_exit`. The Worker entrypoint has two explicit non-zero exits relevant to this fixed invocation: status 64 when its bounded execution request cannot be read/decoded (or the invocation is unsupported), and status 78 when the Security task/entitlement probe is unavailable. The Service previously discarded the exit status and stderr, collapsing both into one generic code.

The Service now maps only these exact process statuses to fixed protocol error codes: `worker_execution_request_invalid` (64) and `worker_entitlement_probe_unavailable` (78); all other statuses retain `worker_process_nonzero_exit`. It does not expose stderr, paths, command output or arbitrary process text, and it does not relax request validation, signing, sandbox or network policy. RunnerTests cover both mappings and the generic fallback.

macOS RunnerTests and a live Diffusers retry are pending. This source change is diagnostic only; no install success is claimed.

## 2026-12-07 — Request-bound Worker preflight failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A live Diffusers install reported `OFFLINE_RUNTIME_XPC_WORKER_CREATE_ENVIRONMENT_WORKER_PROCESS_NONZERO_EXIT`. Source tracing showed the Service maps a non-zero exit from the embedded Worker process to `worker_process_nonzero_exit`. This code does not identify the exact runtime exit path. One opaque path in the Worker is its combined preflight/input guard: it returns no protocol response for rejected effective App Sandbox, inherited sandbox, network-client entitlement, trusted Service parent, or request input/decoding; for a decoded-request preflight rejection, the entrypoint exits with status 64 and the Service discards the fixed stderr explanation.

For a bounded, valid, non-probe request, the Worker now decodes the request first and returns a request-bound protocol-v1 failure response for each security preflight rejection:
- `worker_sandbox_disabled`
- `worker_sandbox_inheritance_disabled`
- `worker_network_client_enabled`
- `worker_service_parent_invalid`

Malformed/unreadable requests remain fail-closed with no response. No entitlement, signing, sandbox, network, command, or execution gate is relaxed. Added deterministic regression coverage for the preflight classifier. macOS RunnerTests, signed XPC execution and live Diffusers retry remain pending; this change is not evidence of a successful install.

## Structured Worker execution failures

The XPC Service must not collapse distinct Worker execution failures into a nil reply. For a valid non-probe command request, preflight, workspace setup, Worker signature, process launch/input, timeout, abnormal termination, nonzero exit, response validation and workspace-finalization failures are returned as a bounded protocol-v1 `Response` with `status=failed` and a fixed allowlisted `error_code`. This lets the Backend retain the failing command stage and safe reason code. Invalid or undecodable requests still fail closed with a nil reply. This is diagnostic/error-contract handling only: it does not relax peer signing, sandboxing, Worker readiness, command allowlists, wheel validation, network restrictions or execution gates.

## Execute-command XPC failure categories

Follow-up to the Backend stderr-preservation fix: the signed OfflineRuntimeClient now emits the XPC client's fixed execute-command failure category (`xpc_execute_connection_interrupted`, `xpc_execute_connection_invalidated`, `xpc_execute_connection_timed_out`, `xpc_execute_invalid_response`, etc.) instead of collapsing all execute-command XPC errors into `xpc_stage_transfer_failed`. Backend maps only the exact bounded `xpc_execute_[a-z0-9_]{1,80}` token to `offline_runtime_xpc_worker_execute_<reason>`; arbitrary stderr remains suppressed. Added a classifier regression. Source commits: `f60cbad26efa9de35f333eac134b124c2b309a9b`, `2571cfb7a4e2fe3f9cea3d46491886736e1a0442`, `8dcfddd09cad71de5450b6a82aa19bde9799ad8b`. Local Backend tests/Ruff/compileall and macOS Runner/Service build/XCTest are pending. No live XPC or install PASS is claimed.

## Worker command transport diagnostic preservation

The Backend XPC command adapter now retains the Helper's bounded stderr and, when a fixed Worker command exits nonzero without a valid JSON response, surfaces only a recognized safe diagnostic token. `xpc_stage_transfer_failed` is mapped to `offline_runtime_xpc_worker_stage_transfer_failed`; unrecognized stderr (including paths/free-form text) remains hidden and the generic `offline_runtime_xpc_worker_command_transport_failed` is retained. Added regressions for both allowlisted mapping and sensitive-text rejection. This is diagnostic-only: no Worker execution, wheel, sandbox, network, signature, consent or install policy changed. Source/test commits: `4cb45c7e7228667e82c170583f09c6eed08e15e3`, `6db7d10fd10fe303f56f6cc28cb9a58984fa3ca5`. Local unittest/Ruff/compileall and a repeat live Debug install are pending; no install success is claimed.

## Managed Worker command failure diagnostics

The Backend validates the bounded Worker response envelope and retains the fixed `error_code` when `status` is `failed` or `cancelled`. The surfaced Backend error includes the request's fixed command stage (create_environment, install_wheels or validate_environment), rather than collapsing every negative Worker response into `offline_runtime_xpc_worker_command_failed`. This is diagnostics only; Worker command allowlists, offline pip flags, sandbox/network posture, signing checks and execution gates are unchanged. The Worker currently reports stable categories, not raw pip stdout/stderr; a generic `worker_command_failed` therefore means the fixed command returned nonzero and does not expose package output.

## Runner capability stdout contract

Flutter Debug Runner may print its standard Dart VM-service localhost banner before the capability JSON. Backend accepts only that exact bounded banner as the first stdout line and still requires exactly one valid capability JSON line afterward; any other stdout noise is rejected. This keeps the diagnostic machine-readable without weakening the capability schema or execution gate.

## 2026-12-05 — Runner-owned XPC helper relay (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-checkout Backend no longer launches the inheriting `OfflineRuntimeClient` process itself. It invokes the signed app's Runner executable for the read-only capability probe and fixed helper operations. Runner validates the fixed command set, stage ID, bounded request size, signed-bundle helper path and App Group container, then launches the helper from inside its own App Sandbox. This restores the required sandbox-inheritance parent relationship. The Backend's existing wheel hashing/copying, request validation, timeout/cancellation, output-manifest verification and Installer transaction remain the owner of their respective boundaries.

This is a transport/launch-boundary correction only. It does not establish that the Worker can execute packages under the effective sandbox, does not change the Debug-only execution policy, does not prove Publisher identity, and does not enable Release/Profile execution or Registry activation. Local Python tests/Ruff/compileall, macOS Debug build, Runner XCTest, capability probe and real end-to-end install acceptance are pending.

---

## 2026-12-05 — Diffusers XPC readiness diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend capability probe now retains a bounded readiness reason instead of collapsing every failure to `false`. It distinguishes helper/path availability, probe timeout/process failure, malformed capability responses, staging/Worker readiness, sandbox and inheritance failures, network-client entitlement, and managed-CPython readiness. The API exposes only the sanitized `xpc_readiness_code` for Direct PyPI Diffusers reviews; Desktop validates its restricted identifier shape and displays it with the locked-install explanation. The boolean execution gate remains derived from the exact successful capability contract, and the install path still repeats the capability check before consuming approval. No readiness result is inferred from a UI state, and no security gate is relaxed.

**Validation pending:** local Backend pytest/Ruff/compileall and focused Flutter tests/analyzer. No macOS XPC runtime acceptance or installation is claimed.

---

## Desktop review handling while the Diffusers XPC capability is unavailable

A Direct PyPI Diffusers candidate may be returned for inspection while remaining explicitly non-installable. Desktop must accept the candidate-bound review envelope when `review_metadata_complete=false` and `installable=false`, retain the candidate for transparent display, and keep the Install action disabled. The screen must explain that the signed XPC Worker capability is not verified. Do not convert this state to installable, start a download, or bypass the Backend's repeated XPC capability check.

This is a review/display state only. It does not establish publisher identity from PyPI metadata and does not change the Debug-only Worker gate or Release/Profile fail-closed behavior.

## 2026-12-05 — Debug-only Worker execution capability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Service-side `workerExecutionEnabled` gate is now compile-time scoped: Swift `DEBUG` builds may dispatch the already-implemented fixed Worker sequence; Release/Profile builds compile the gate as `false`. This is not a runtime flag and cannot be enabled by an environment variable or request field.

The capability response advertises execution only when all existing prerequisites pass: App Group staging is available; the embedded Worker has the exact Team-bound code signature and entitlement allowlist; the Worker reports effective App Sandbox and inheritance, no network-client entitlement, and the pinned managed CPython probe is ready. A Debug-enabled response uses the exact status `worker_verified_debug_execution_enabled`; all other states remain non-executable. The Service continues to derive executable, argv, environment and workspace from the closed command allowlist and exact owner-bound stage.

Backend's `DiffusersOfflineXPCStageClient.execution_available()` launches the sandboxed Runner executable with `--offline-runtime-capabilities`; the Runner itself owns the XPC connection and returns the bounded capability JSON. Stage, fixed Worker command and output-transfer requests use the Runner's `--offline-runtime-helper` relay. Only the sandboxed Runner launches the embedded `OfflineRuntimeClient`, so its App Sandbox is inherited by the helper; Backend never launches that inheriting helper directly. The relay accepts only the four fixed stage/command operations, validates the exact stage identifier and bounded request envelope, resolves the helper and App Group from the signed app bundle, and forwards bounded stdin/stdout/stderr. Backend still validates helper/Runner bundle paths, wheel inventory, response schemas, cancellation and timeouts. `RuntimeConsentReview` defaults `xpc_execution_available=false`; the Direct PyPI Diffusers review is approvable only after a successful capability probe. The provider repeats the probe immediately before consuming the one-time approval.

Release/Profile remain fail-closed because their Service capability is false. The change does not add a new user-facing command, arbitrary request parameters, an environment bypass, broader entitlements, network access in the Worker, or an unsandboxed fallback. PyPI metadata digest limitations and publisher-identity flags are unchanged.

**Source commits:** `569ed38017aa98b8f934e31c4c9394dda35de23a`, `fac816f04975255031940a0b09d44e0b66254867`, `e99875018d11c0070f2ed2f5bd59c684673f3eef`, `be2c1f0f926eeace24192379534262ded16f4c95`, `205029a76ccd030d8feb0f7440076d98d2b0a6df`, `6c7f99746b10b3bae8ecaca109c3803089a36811`. Runner/backend regression commits are recorded in the root Project Context.

**Validation pending:** local Python tests/lint/compile, macOS Debug build and Runner XCTest, strict Service/Worker/interpreter code-signature and entitlement inspection, Runner-hosted capability probe, and real in-app PyPI acquisition/install/output publication/import checks. No execution acceptance PASS is claimed.

---

## 2026-12-05 — Move managed CPython into the XPC Service bundle (RUNNER-HOSTED PROBE PASS; XCTEST AND INSTALL PATH PENDING)

Developer-local probe after the signing fix: `python3.14` was correctly signed (Team ID `J2NACNR7GZ`, entitlements exactly `app-sandbox` + `inherit`), but the Runner-hosted capability probe reported `managed_python_interpreter_open_failed` (`managed_python_probe_status=bundle_invalid`, `sandbox_enabled`/`sandbox_inherited` true, network client false). The file existed as a regular executable (`lstat` passed) while `open(O_RDONLY|O_NOFOLLOW)` failed inside the Worker, which indicates the Service's App Sandbox refusing to open files in the host app's `Contents/Resources`. The `errno` is not reported by the diagnostic; this attribution is the most likely cause, not yet confirmed.

The runtime now lives at `OfflineRuntimeService.xpc/Contents/Resources/managed-cpython`, inside the only bundle the Service sandbox (inherited by the Worker) can read and execute. `OfflineRuntimeWorkerProtocol.managedPythonExecutableURL` resolves two levels up from the Worker (`Contents/MacOS` → `Contents`) instead of five, and the bundle validator reads `Resources` from the Service `Contents`; the fixed-ancestry checks are unchanged. `package_macos_backend.sh` requires the embedded Service (the phase already runs after Embed XPC Services), installs the runtime there, removes any legacy copy in the app's `Resources`, then `sign_managed_cpython_macos.sh` signs the Mach-O files and re-seals the Service with `--preserve-metadata=entitlements,identifier,flags,requirements` (adding files invalidates its earlier seal; the nested Worker is not re-signed). RunnerTests' bundle fixture now builds the runtime under the Service bundle and asserts the interpreter path resolves there.

**Validation result:** developer-local clean Debug build and Runner-hosted probe PASS (`managed_python_probe_status=ready`, `worker_ready=true`, `.xpc` strict verification and entitlements intact); see `docs/history/VALIDATION_LOG.md`. **Still pending:** Runner XCTest for this change and the install path. Original checklist: clean Debug build; `codesign --verify --strict` of the `.xpc` and Worker; `codesign -d --entitlements - --xml` of the XPC Service still showing its App Group + sandbox entitlements; then the Runner-hosted `--offline-runtime-capabilities` probe. Expected: `managed_python_probe_status=ready`. If it still fails, the allowlisted code identifies the next gate (`launch_failed`/`abnormal_termination` would point at launch or library validation of the Python Mach-O files). Execution gates stay false.

---

## 2026-12-05 — Sign managed CPython for sandbox-inherited Worker launch (SOURCE; MACOS VALIDATION PENDING)

Root cause of the Worker's managed-CPython probe failure: `package_macos_backend.sh` copied the pinned python-build-standalone runtime into `Contents/Resources/managed-cpython` with `ditto` and never signed it. The Worker runs with App Sandbox + `com.apple.security.inherit` and spawns `python3.14` as a child. A sandboxed parent can run a child only when the child's own signature carries exactly `app-sandbox` + `inherit`, and (library validation) every Mach-O it loads is signed by the same identity. The upstream files are unsigned/ad-hoc, so the child is terminated at launch (`managed_python_launch_failed` / `managed_python_abnormal_termination`) even though bundle validation (`managed_python_bundle_valid`) passes.

New `backend/scripts/sign_managed_cpython_macos.sh`, called at the end of the packaging phase (before Xcode seals the app), signs every Mach-O under `python/` (`*.dylib`, `*.so`, `bin/*`) with the build's `EXPANDED_CODE_SIGN_IDENTITY`, then signs `python3.14` last with `OfflineRuntimeWorker/ManagedPython.entitlements` (exactly `app-sandbox` + `inherit`). It then runs strict `codesign --verify` on each file and fails the build if the interpreter's entitlements are not exactly those two. Ad-hoc/missing identity fails closed; `CODE_SIGNING_ALLOWED=NO` skips with a warning. `--timestamp` is used for Release and `--options runtime` only when `ENABLE_HARDENED_RUNTIME=YES`. No Worker/Service verifier, entitlement allowlist, Team-bound check or sandbox setting was relaxed; `execution_enabled=false` is unchanged.

**Validation pending (target macOS):** clean Debug build; `codesign -d --entitlements - --xml .../managed-cpython/python/bin/python3.14` shows only the two keys; `codesign --verify --strict` on the interpreter and `libpython3.14.dylib`; then the Runner-hosted `--offline-runtime-capabilities` probe should report `managed_python_probe_status=ready`. Linux-side checks only: `bash -n`, `shellcheck`, and guard-branch runs of the script. If the probe still fails, the allowlisted failure code identifies the next gate (e.g. the sandbox profile denying `process-exec` of a path outside the XPC bundle would need the runtime moved into the Service bundle). Known follow-up risk, not changed here: `venv --copies` of a shared-library CPython must be able to resolve `libpython3.14.dylib` from the copied interpreter.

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

## 2026-12-04 — Read-only Worker runtime probe diagnostics

The Runner-hosted `--offline-runtime-capabilities` response now includes a bounded `diagnostics` object. It separates Worker Process launch, timeout, termination status and stdout response validation from the Worker-reported effective sandbox/inheritance/network entitlement values and the managed-CPython bundle/startup result. Python probe failures use a fixed allowlist (`bundle_invalid`, `launch_failed`, `timed_out`, `nonzero_exit`, `output_unavailable`, `unexpected_output`, `ready`, or `not_run`); raw NSError text, paths, environment values and arbitrary subprocess output are not forwarded.

The diagnostic is read-only: it invokes only `--protocol-version` and the Worker's existing bounded `python3.14 --version` preflight. The Python version check runs only after the Worker confirms effective sandbox and sandbox-inheritance entitlements and confirms the network-client entitlement is disabled. It does not create a venv, invoke pip, install wheels, transfer Runtime output or mutate the Registry. Both Swift and Backend execution gates remain false. Target-macOS Xcode build/XCTest and a fresh Runner-hosted capability probe are required before interpreting the new fields as runtime evidence.

---

## 2026-12-03 — Verified App Group wheel stage copied into private Worker workspace (SOURCE + REGRESSION COMMITTED; MACOS VALIDATION PENDING)

The XPC `verifyStage` path now performs a second, service-owned handoff after validating the exact App Group stage: it creates a fresh workspace below the XPC Service's private temporary directory and copies only the declared wheel inventory into its private `wheels/` directory. The workspace also receives private `tmp/` and `home/` directories plus a 0600 owner marker containing the exact original install request. The Worker receives no App Group path and no caller-selected destination. Copying uses descriptor-relative `openat`/no-follow operations, bounded 64 KiB reads, regular-file/owner/link-count/mode/size checks, SHA-256 verification of source and destination, fsync, and request-bound cleanup. The request decoder now caps aggregate wheelhouse size at 2 GiB (in addition to the per-wheel/count limits).

`discardStage` first removes only a matching request-owned Worker workspace, retaining its owner marker if bounded cleanup fails, then discards the App Group stage. No XPC method dispatches Worker package commands; the Service still launches only `--protocol-version`, and `execution_enabled=false` remains unchanged.

RunnerTests source covers exact wheel copying, private directory/file modes, owner-marker binding and mismatch retention, cleanup, symlinked workspace-root rejection and aggregate wheelhouse overflow. Source commits: StageStore/workspace `13b8b505`, lifecycle integration `9ba62083`, aggregate protocol bound `2e4240a5`, regression tests `4a924455`, and subsequent cleanup/descriptor/capacity hardening through `e7ac7bba`; owner-marker mismatch regression `30430df4`. The previous 63/63 Runner XCTest PASS predates this slice; rerun Xcode build/XCTest on macOS before treating it as validated. Effective sandbox/network confinement and real Worker execution remain separate gates.

---

## Worker fixed-command execution core — SOURCE + REGRESSION COMMITTED; LOCAL MACOS VALIDATION PENDING

The embedded Worker now has a private `--execute-request` entrypoint that accepts one bounded protocol-v1 request on stdin and returns the existing strict bounded response envelope. It is not exposed by the XPC Service yet; the Service continues to launch only `--protocol-version`, and the capability response still reports `execution_enabled=false`.

The Worker-side allowlist maps only:
- `create_environment`: pinned app-bundled CPython 3.14.10, `-I -m venv --copies`, fixed `runtime/venv` destination.
- `install_wheels`: the venv interpreter with `pip install`, explicit `--no-index --no-deps --no-cache-dir`, and only the declared wheel paths.
- `validate_environment`: `pip check` followed by imports of the fixed Diffusers runtime modules.

The command planner derives executable, working directory and environment from the signed Worker bundle and a private TMPDIR workspace bound to the validated stage ID. Caller-controlled executables, shell strings, paths and environment values are not accepted. The Worker checks its App Sandbox/inheritance/no-network entitlements and the exact Team-bound XPC Service parent before dispatch. It reopens each wheel with no-follow semantics and rechecks file type, owner, link count, mode, size and SHA-256 before pip can read it.

CPython subprocesses are launched with `posix_spawn` (no shell), in a dedicated process group, under one request-wide monotonic deadline. Stdout and stderr are drained independently with a 256 KiB cap each; cancellation, timeout, output overflow, launch failure and non-zero exit produce bounded path-free error codes. The worker does not return command output to the caller.

**Explicit remaining boundary:** XPC Service dispatch, creation/copying/ownership of the Worker workspace from the verified App Group stage, command-sequence state, Runtime output transfer and managed Installer integration are not implemented in this slice. No package command is reachable through XPC yet. Do not enable Worker execution, Registry publication or Runtime activation.

Source commits: Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; shared command-plan/protocol `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`. RunnerTests regression commits: `6b0ff2c5`, `0412a80e`, `6e7c1012`. Local macOS Xcode build, Runner XCTest, signed parent/Worker execution, cancellation/timeout process tests and effective sandbox/network-confinement checks have **not** been run after these changes.

---

## Managed CPython process-start readiness

The Worker readiness preflight now launches only the fixed app-bundled `python3.14` executable with `--version`, a minimal fixed environment, and the Worker bundle directory as its working directory. Readiness requires a successful normal exit and exact bounded output for CPython 3.14.10. The probe has a one-second deadline and escalates from SIGTERM to SIGKILL; no wheel, pip, import or package-controlled code is run. This confirms interpreter startup only, not venv creation, imports, pip availability, dynamic dependency closure or sandbox filesystem/network policy. Regression source checks exact version output, drift, extra output and size bounds. Commits: `481c169307f54330b07e3bb2bb67156a77f46e2f`, `facea52f062dbdfb580eb21d09a42296175864f5`, `eb7152c5c51f9850ee1cdf1f2764c540f8542db4`, `d0754c2739ef389dcc0b5d08284048d2aca49f69`, `1b857c93ccbdf639acdd3fc70b652070842ef440`. macOS/Xcode/XCTest and effective sandbox validation are pending.

---

## Managed CPython architecture preflight

Before reporting Worker readiness, the probe now verifies the fixed managed CPython bundle's executable and shared library are real regular files and contain a 64-bit little-endian ARM64 Mach-O header (`MH_MAGIC_64`, `CPU_TYPE_ARM64`). The eight-byte header is read through `O_NOFOLLOW`; no interpreter execution occurs. This supplements, but does not replace, the exact pinned provenance validation. It does not validate dynamic-library loading, interpreter startup/imports, or effective sandbox behavior. Source/test commits: `d9a1ca622be1056bb6d660cddf033675202fea34`, `a01d26591932c42160ccb4335fe44f64876feb7a`. macOS/Xcode/XCTest validation is pending.

---

## 2026-12-03 — Require the pinned managed CPython bundle for Worker readiness (SOURCE + REGRESSION COMMITTED; MACOS VALIDATION PENDING)

The Worker entitlement probe now also validates the packaged CPython runtime at the fixed app-relative path `Contents/Resources/managed-cpython`. It checks the fixed XPC/Runner bundle ancestry, rejects symlinked or non-directory path components, requires a regular executable `python/bin/python3.14`, regular `libpython3.14.dylib` and CPython license notice, and reads `PROVENANCE.json` with `O_NOFOLLOW`, a regular-file check and a 4 KiB bound. The JSON must have exactly the pinned 20261124 release/asset fields, including asset ID `788331023`, size `27090882`, SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`, CPython `3.14.10`, and `macos-arm64` target. A missing, drifted, symlinked or malformed runtime makes the probe report `worker_ready=false`.

This is a fixed-runtime presence/provenance preflight, not a Mach-O execution/import test and not an execution capability. Worker invocation remains probe-only; no CPython or pip process is launched and `execution_enabled=false` remains invariant. Source commits: `0eb47585511d12ae369bca809700f49bba19133d`, `edbb010ed84e077388a1d18137fde2fc5ee57475`, `516c7f63859ac473c2ad844111527d5241f21249`, `c7d0539d6f12718e6c3a94407276247a80d07bb9`; regression commits: `a920ca4fb9645804b169a277de620a6f2740daf4`, `0753b13c5882fd34e24d887394bd07a26daff8b2`. A standalone Swift 6.2.1 Linux harness passed valid metadata, provenance digest drift and interpreter symlink rejection. Full XCTest and target-host macOS validation remain pending.

---

## 2026-12-03 — Strict nested Worker wheel descriptor schema (SOURCE + REGRESSION COMMITTED; MACOS VALIDATION PENDING)

The shared v1 Worker request decoder now checks each wheel object has exactly the three contract fields: `filename`, `size_bytes`, and `sha256`. This closes a Codable behavior gap where unknown nested keys could be silently ignored despite exact top-level key validation. Added Runner XCTest cases rejecting an unexpected nested key, a missing required key, and a non-object wheel entry.

Source: `ca92226fd5d89cd0250df4390faf8370715f55ec`; tests: `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift 6.2.1 Linux schema smoke harness passed; full XCTest and macOS/XPC integration were not run. Worker remains probe-only and `execution_enabled=false`.

---

## 2026-12-03 — Backend wheel-transfer adapter deadline and basename hardening (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

The Backend adapter now matches wheel names against a literal `.whl` suffix and uses the per-request timeout value for the signed helper subprocess, keeping the Worker request's declared deadline and actual process deadline aligned. Regression coverage now cancels after a partial multi-chunk wheel copy and verifies the request-specific timeout independently of the Client default.

Source commit: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`; regression commit: `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Only a standalone Python regex smoke check passed. Python compile, focused unittest, Ruff and target-host macOS validation remain pending. The adapter is not yet connected to the Installer transaction and Worker execution/output transfer remain unavailable.

---

## 2026-12-03 — Backend XPC wheel-transfer cancellation lifecycle (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Backend XPC staging adapter now accepts an optional cancellation callback for wheelhouse transfer. It checks cancellation during source-wheel hashing and copying, then polls while awaiting the signed `OfflineRuntimeClient` helper in a dedicated process group. Cancellation terminates the process group using SIGTERM with SIGKILL escalation. Cancellation is surfaced as the stable `offline_runtime_xpc_helper_cancelled` error. The adapter then attempts to discard the remote owned stage and performs bounded cleanup of its local App Group transfer source stage.

Regression source covers cancellation during source-wheel copying and a long-running helper, and verifies local transfer-stage cleanup. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; test commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

Local Python compile/unittest/Ruff and target-host macOS validation have not been run. This closes only the helper cancellation source slice; it does not connect the adapter to the managed installer or authorize Worker execution, output transfer or Registry publication.

---

## 2026-12-03 — Embedded Worker verification and Runner-hosted XPC capability probe PASS

Developer-local evidence on the clean Debug app built from the committed project settings:

- Embedded Worker path: `Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker`.
- Worker CodeDirectory Identifier: `dev.miladshz.myagent.OfflineRuntimeWorker`.
- Worker Team ID: `J2NACNR7GZ`.
- Worker `codesign --verify --strict --verbose=4`: PASS; `valid on disk` and `satisfies its Designated Requirement`.
- XPC Service Identifier: `dev.miladshz.myagent.OfflineRuntimeService`.
- XPC Service Team ID: `J2NACNR7GZ`.
- XPC Service strict signature verification: PASS.
- Runner-hosted `--offline-runtime-capabilities`: exit 0; returned `worker_ready=true`, `status=worker_verified_execution_disabled`, `staging_available=true`, `execution_enabled=false`.

This confirms the Runner can obtain the Service capability response and the Service accepts the embedded Worker under the existing exact signing identity checks. The probe is read-only. The `staging_available` field does not prove a stage transaction or data transfer. Do not enable execution based on this result. The Worker remains non-executing; App Sandbox, inherited sandbox, Team-bound signing and peer checks remain intact.

Still required: relevant macOS XCTest execution; end-to-end prepareStage/writeWheelChunk/verifyStage/discardStage validation; bounded output transfer; confinement and negative-path tests; cancellation/timeout validation. Batch 3 remains PARTIAL/BLOCKED and Registry/package execution gates remain closed.

## 2026-12-03 — Pass the exact Worker identifier to codesign (TARGET VALIDATED; EMBEDDED VALIDATION PENDING)

The Worker target is a Mach-O tool, and its `CODE_SIGNING_IDENTIFIER` build setting was present in effective build settings but did not appear in Xcode's actual `codesign` invocation. Consequently, the CodeDirectory identifier defaulted to the executable name `OfflineRuntimeWorker`, which correctly failed the Service's exact signing-identifier check.

A developer-local diagnostic build passed this explicit override:

```bash
xcodebuild \
  -project macos/Runner.xcodeproj \
  -target OfflineRuntimeWorker \
  -configuration Debug \
  OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker" \
  -verbose build
```

The verbose log showed `codesign --force --sign ... --identifier dev.miladshz.myagent.OfflineRuntimeWorker ...`. The resulting signature reported the fully-qualified identifier and Team ID `J2NACNR7GZ`; `codesign --verify --strict --verbose=4` reported both `valid on disk` and `satisfies its Designated Requirement`.

The proven flag is now persisted in both Worker Debug and Release build configurations as `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"`. Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`. This is a signing invocation correction only: exact verifier policy, Team-bound identity, App Sandbox, inheritance/network restrictions and `execution_enabled=false` remain unchanged.

**Next local acceptance:** pull the commit; clean-build the Debug Runner without a command-line signing override; inspect `Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker` with `codesign -dv --verbose=4` and `codesign --verify --strict --verbose=4`; then rerun the read-only capability diagnostic. The direct Worker-target override build does not prove that the persisted setting is honored by Runner's dependency/embed build. XCTest and full staging/transfer/confinement validation remain pending. Do not enable execution or Registry publication.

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

## Safe capability diagnostic failure categories

The Runner-hosted `--offline-runtime-capabilities` diagnostic emits `xpc_capability_probe_failed:<code>` with a fixed allowlisted code when the read-only capability request fails. Categories include connection interruption/invalidation/timeout, invalid response, unsupported schema, unavailable signing identity, remote-object failure and unexpected local errors. Raw NSError descriptions, paths and arbitrary server-provided strings are never printed. This preserves actionable failure classification without leaking potentially sensitive process or filesystem details.

The remote-object proxy error is distinguished from a generic connection invalidation. XCTest asserts the stable mapping and the unknown-error fallback. Source commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`; regression commit: `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`. Local validation pending. This change is observability-only and does not authorize Worker execution.

---

## 2026-12-03 — Canonical embedded Worker path

Xcode's current Embed Offline Runtime Worker copy phase places the executable in the XPC bundle at `Contents/MacOS/OfflineRuntimeWorker`. The shared `OfflineRuntimeWorkerProtocol.workerExecutablePathComponents` constant is the single fixed path contract consumed by both static code-signature validation and the bounded runtime identity probe. The Service checks that `Contents` and `Contents/MacOS` are real directories, and that the Worker is a regular executable file before applying the existing exact bundle-identifier, Team ID, strict code-signature and entitlement checks. No caller-supplied path is accepted.

Developer inspection found the previous verifier looked under `Contents/Executables`, a directory not produced by the configured Xcode embed phase. Source commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40`, `e94c08442a4d769ddb74cc49a3960ff439e4104a`; path regression test: `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e`. Local validation after this correction is pending. This correction does not enable package execution: `execution_enabled=false` remains invariant, and staging/transfer/dispatch/Registry gates remain closed until their separate validation requirements pass.

---

## Runner-hosted capability diagnostic startup isolation

The exact `--offline-runtime-capabilities` Runner invocation is handled before calling `FlutterAppDelegate.applicationDidFinishLaunching`. It therefore does not initialize Flutter or the normal Debug backend/authentication path; it runs only the existing bounded `getCapabilities()` XPC call from the sandboxed Runner process. All ordinary launches continue through the Flutter superclass. This diagnostic performs no stage creation, wheel transfer, package execution or Registry mutation, and the capability invariant remains `execution_enabled=false`.

Source commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. Local build, XCTest rerun and live handshake for this change are pending. A successful capability probe is not package-execution authorization.

---

## 2026-12-02 — Read-only capability handshake CLI (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The embedded `Contents/MacOS/OfflineRuntimeClient` has a new fixed `--capabilities` invocation for integration diagnostics. It calls only `OfflineRuntimeXPCClient.getCapabilities()`, which applies the existing exact service Team-ID signing requirement and five-second timeout. The helper serializes a bounded (<=4 KiB) JSON response containing exactly `schema_version`, `staging_available`, `worker_ready`, `execution_enabled` and `status`. On success it exits 0 and writes one JSON line; on handshake/decoding failure it emits `xpc_capability_probe_<allowlisted_code>` to stderr and exits 68. The Backend accepts only this fixed prefix and bounded identifier shape; arbitrary stderr, raw errors and paths are discarded. Invalid two-argument commands exit 64. No request is read from stdin and no stage, wheel transfer, package execution or Registry mutation occurs.

Run against the signed app bundle after one local build:

```bash
"$APP/Contents/MacOS/OfflineRuntimeClient" --capabilities
```

This is the intended first live XPC handshake diagnostic; it has not yet been run locally. Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`. Worker execution remains disabled and Registry gates remain closed.

---

## 2026-12-02 — Worker signing base-entitlement injection disabled (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Worker target now disables `CODE_SIGN_INJECT_BASE_ENTITLEMENTS` in both Debug and Release. The developer-reported signed Worker had `com.apple.security.get-task-allow=true`, despite the source entitlement file declaring only `app-sandbox=true` and `inherit=true`. `xcodebuild -showBuildSettings` showed the cause: `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=YES`. The shared signing-metadata policy already permits only the two required sandbox entitlements and an optional `get-task-allow=false`; therefore the injected true value causes the service's Worker verification to fail closed. Disabling base-entitlement injection preserves the existing sandbox, inheritance and Team-ID requirements; it does not enable execution.

Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`. Local rebuild and signed entitlement verification are pending. Run the capability handshake only after confirming the signed Worker no longer has `get-task-allow=true`. Keep `execution_enabled=false`.

---

## Runner XPC embed destination correction (2026-12-02; LOCAL VALIDATION PENDING)

The Runner `Embed XPC Services` PBXCopyFilesBuildPhase previously had `dstSubfolderSpec = 16` but an empty `dstPath`. It now explicitly targets `$(CONTENTS_FOLDER_PATH)/XPCServices`, retaining the XPC Services destination spec, `CodeSignOnCopy` / `RemoveHeadersOnCopy`, Runner-to-Service dependency, and `wrapper.xpc-service` product reference. Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.

The developer-reported build after the prior product-file-type correction succeeded but the service was still absent from the app. A grep of the supplied build log found no XPC copy action. This correction addresses the empty destination path; it is not yet locally validated. Next acceptance: one Debug build; confirm `Contents/XPCServices/OfflineRuntimeService.xpc` and `Contents/MacOS/OfflineRuntimeWorker` inside the service; verify the pristine nested signatures and effective entitlements; then run the read-only capability handshake. Do not enable execution or Registry publication.

---

## Runner XPC product embedding correction (2026-12-02; LOCAL VALIDATION PENDING)

The `OfflineRuntimeService` native target is declared as `com.apple.product-type.xpc-service`. Runner already depends on that target and has an `Embed XPC Services` copy phase targeting the XPC Services bundle directory. The product `PBXFileReference` is now explicitly typed as `wrapper.xpc-service` rather than the generic `wrapper.xpc`, matching the Xcode-normalized local project reference supplied during diagnosis. Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.

**Validation pending:** run the Debug workspace build on macOS; verify `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc` and `Contents/MacOS/OfflineRuntimeWorker` exist; run strict nested code-signature verification before launching Python or otherwise mutating the bundle; inspect effective service/Worker entitlements; then exercise the read-only capability handshake. A successful build alone does not establish XPC launch or sandbox enforcement. Do not enable execution or Registry publication.

## 2026-12-02 — Local macOS Debug build and managed CPython smoke test (USER-REPORTED PASS; XPC integration pending)

The developer reported `xcodebuild` completed with `** BUILD SUCCEEDED **` for the Debug Runner workspace on Apple Silicon. In the resulting `desktop.app`, both the managed CPython 3.14.10 executable and `managed-cpython/PROVENANCE.json` existed. Direct invocation of the bundled interpreter with isolated mode and imports of `sys`, `encodings` and `pathlib` succeeded, printing CPython 3.14.10 and the expected in-bundle executable path. This confirms local Debug build, runtime presence/provenance-file presence, and a basic interpreter/stdlib smoke test. The supplied output does not show provenance JSON content/schema validation, nested code-signature/entitlement inspection, live XPC handshake/staging/transfer, Worker process confinement, output transfer, cancellation/timeout behavior or package execution. Those remain pending; `execution_enabled=false` and Registry publication gates remain closed. This is developer-reported evidence, not an independently executed validation by the agent.

## 2026-12-02 — CPython install-only archive directory-entry compatibility fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's Xcode build completed PyInstaller packaging and produced the pinned CPython 3.14.10 ARM64 archive. Direct inspection with `tar -tzf` showed the interpreter, shared library and standard-library payload files (including `LICENSE.txt` and `__future__.py`), but no explicit `python/lib/python3.14/` directory member. The packaging validator incorrectly required that directory metadata entry. It now validates the required regular-file payload and retains the post-extraction directory/license checks. This does not relax path, symlink, member-type, size or digest validation.

Source commit: `86d351c05d04c5d88d9962f8d4fdb5e0c31c292e`.
Local archive extraction, Xcode rebuild, signed-bundle inspection and XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

## 2026-12-02 — Reapplied OpenStep conditional-key quoting

The three macOS SDK-qualified `CODE_SIGN_IDENTITY[sdk=macosx*]` keys must be quoted in OpenStep `project.pbxproj` syntax. Re-inspection of `main` found these keys unquoted despite the earlier correction record; the source has now been corrected again. After pulling, validate project and workspace scheme discovery with `xcodebuild -list` before attempting the Debug build. A `plutil -lint` result alone should not be treated as conclusive for an Xcode OpenStep project file. This source correction does not establish build or signing success.

## 2026-12-02 — macOS command-line target signing and automatic provisioning

The Worker and Client are command-line products, for which Xcode may otherwise resolve the macOS SDK's legacy `Mac Development` identity. The project now sets the macOS-SDK-qualified signing identity to the developer-selected `Apple Development` identity at project scope, so the Worker and Client use the same certificate family as Runner and the XPC service. This does not weaken the Team-ID-bound XPC checks or entitlements.

Automatic signing is already selected for Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient. When building from the command line, Xcode also needs permission to create/download the corresponding Mac App Development provisioning profiles. After `flutter pub get`, run from `desktop/`:

```bash
xcodebuild \
  -workspace macos/Runner.xcworkspace \
  -scheme Runner \
  -configuration Debug \
  -destination 'platform=macOS' \
  -derivedDataPath build/macos \
  -allowProvisioningUpdates \
  build
```

All four native targets must resolve to the same ten-character `DEVELOPMENT_TEAM` and Apple Development identity. The macOS App Group identifier is the team-prefixed form `<Team ID>.dev.miladshz.myagent.offline-runtime`; macOS does not require this form to be registered in the Developer Portal or included in a provisioning profile. The entitlement and Info.plist value are derived from `DEVELOPMENT_TEAM`, and runtime code verifies that they match the signed Team ID. Do not use an ad-hoc signature for this Team-bound profile. A successful build must still be followed by nested signature and entitlement inspection and a live XPC test. See [Apple's macOS App Group container guidance](https://developer.apple.com/documentation/xcode/accessing-app-group-containers).

## 2026-12-02 — Local macOS signing configuration

Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient must be signed by the same Apple Development Team because the XPC boundary validates peer Team identity and the service/worker use the dedicated App Group entitlement. Project-level signing settings are shared by all native targets. Each developer may create the ignored `Runner/Configs/LocalSigning.xcconfig` from `LocalSigning.xcconfig.example` and set `MYAGENT_DEVELOPMENT_TEAM` to their own ten-character Team ID. The file is deliberately excluded from Git. The default signing identity is `Apple Development`; ad-hoc signing is not suitable for this App Group/XPC configuration. A visible App Groups capability in Xcode is not, by itself, proof that provisioning and the signed embedded products are valid; verify with a local Xcode build and signed-bundle inspection.

## 2026-12-02 — Worker probe path and output hardening

The static verifier now lstat-checks both Contents and Contents/Executables as real directories before checking the Worker executable as a regular executable file, preventing symlinked bundle-directory redirection. Probe stdout is read with a 513-byte cap; empty or oversized output fails closed. RunnerTests also covers successful worker_ready with execution_enabled=false, and the current RunnerTests source contains 55 uniquely named test methods.

The worker remains probe-only. No package command is dispatched and no installation/Registry activation is enabled.

---

## 2026-12-02 — Bounded Worker runtime entitlement probe (SOURCE; package execution disabled)

After static signature validation, the XPC service now launches only the fixed embedded Worker executable with the single argument --protocol-version. The child receives a minimal fixed environment, null stdin/stderr, and a two-second execution deadline with terminate/SIGKILL escalation. The Worker uses Security.framework SecTask APIs to report its own App Sandbox, sandbox-inheritance and network-client entitlement state. The service accepts only an exact bounded JSON probe response with the expected Worker identity/version, sandbox and inheritance enabled, network-client disabled, and execution_enabled=false.

The service may now report worker_ready=true only when the App Group is available, the nested Worker signature/entitlement allowlist passes, and the bounded child probe exits successfully with the expected runtime entitlement response. The status is worker_verified_execution_disabled. This is a runtime entitlement probe, not proof of network/filesystem policy enforcement. The XPC service now exposes getCapabilities, prepareStage, writeWheelChunk, verifyStage and discardStage; it can create an owned stage, transfer and verify the exact wheel inventory, and clean up that stage. It still does not dispatch a package command, create a venv or publish Runtime records. execution_enabled remains false and the install/Registry gate remains closed.

Regression source covers valid sandboxed probe output and rejection of missing sandbox, network-enabled, execution-enabled, unexpected-field and oversized responses. Linux parser/type-check and direct protocol harness passed on source-equivalent files; macOS Security.framework, Process/XPC behavior and XCTest remain pending.

---

## 2026-12-02 — Embedded Worker static signature preflight (SOURCE; runtime gate closed)

The XPC service now resolves only the fixed Contents/Executables/OfflineRuntimeWorker path, rejects a missing, symlinked, non-regular or non-executable file, and validates its nested code signature with strict validation against the exact Worker bundle identifier and the build Team ID. The extracted signing metadata is checked by the shared protocol policy: App Sandbox and sandbox inheritance must both be true; only those entitlements plus an optional false get-task-allow are accepted. Network, user-selected-file, automation, temporary-exception and other extra entitlements are rejected. The shared policy helper is compiled into the XPC service and RunnerTests.

Historical status at the static-preflight milestone: this did not establish the Worker effective runtime sandbox or launch it. The subsequent bounded runtime entitlement probe, documented above, now performs that fixed probe. Package command dispatch and execution remain disabled; execution_enabled=false and the install/Registry gate remains closed.

---

## 2026-12-02 — Worker request/response protocol v1 source contract (dispatch disabled)

The shared worker protocol helper now defines a typed v1 request and response model. Requests are bounded to 64 KiB and require the exact seven-field schema: `schema_version`, `request_id`, `command`, `stage_id`, `bundle_fingerprint`, `timeout_seconds`, and `wheels`. Each wheel descriptor contains exactly `filename`, `size_bytes`, and `sha256`. Request and stage identifiers are fixed 32-character lowercase hexadecimal tokens; the bundle fingerprint and wheel digest are 64 lowercase hexadecimal characters; timeout is 1–1800 seconds; the inventory is limited to 128 sorted, unique, safe basename-only `.whl` descriptors, each with a size from 1 byte through 2 GiB. XPC wheel chunks are capped at 256 KiB. The command enum is closed to `probe`, `create_environment`, `install_wheels`, and `validate_environment`; only `install_wheels` may carry a non-empty wheel inventory. Responses have a bounded typed model and stable, path-free error codes.

The Worker executable still accepts only the read-only `--protocol-version` probe. The XPC service exposes `getCapabilities`, `prepareStage`, `writeWheelChunk`, `verifyStage`, and `discardStage`. `prepareStage` validates the install request and creates a private App Group stage. `writeWheelChunk` accepts strictly sequential chunks no larger than 256 KiB, enforces the declared size and SHA-256 for each wheel, and writes through descriptor-relative no-follow file operations. `verifyStage` requires the exact expected directory inventory, regular-file ownership/mode/link-count checks, exact sizes and SHA-256 digests for every wheel, and a fresh Worker readiness probe. The stage store limits active stages to eight and performs bounded recursive cleanup without following symlinks; the owner marker is retained until cleanup succeeds. Exact wheel transfer and verification are now implemented. Package execution remains disabled; `execution_enabled=false` and installation/Registry activation remain blocked.

Regression source covers valid install requests, unknown fields/commands, unsafe stage and wheel paths, invalid bounds, duplicate/missing wheel inventory, oversized requests and unsafe response error codes. Linux Swift type-check and protocol harness evidence is recorded in the Validation Log; XCTest and macOS/Xcode validation remain pending.

---

## Worker executable scaffold — source and regression committed, execution disabled

The Xcode project now defines a separate `OfflineRuntimeWorker` command-line target and embeds its executable in the XPC service's Executables directory using code-sign-on-copy. The worker target uses a dedicated entitlement file containing only App Sandbox and `com.apple.security.inherit`; it does not declare network or user-file entitlements.

The worker's invocation contract is factored into `OfflineRuntimeWorkerProtocol`, shared by the executable and RunnerTests. It accepts exactly `--protocol-version`, emits a bounded (512-byte maximum) fixed JSON response identifying protocol v1 with `execution_enabled:false`, and rejects every other argument shape. Regression source covers the accepted probe, response fields/size and rejected install/path/extra-argument invocations.

At the original scaffold milestone the service did not launch or verify the worker. That historical state is superseded by the dated static-signature and runtime-entitlement probe updates above. Current source validates the fixed embedded worker's strict code signature and entitlement allowlist, then launches only its bounded `--protocol-version` probe. The service may report `worker_ready=true` after that probe, but `execution_enabled` remains false. App Group stage ownership/transfer, install-command dispatch, CPython execution, Backend integration and macOS validation remain pending. The installation/Registry gate remains closed.


# Managed Offline Runtime — macOS XPC Boundary

## Scope of the first native slice

The initial native slice established the signed XPC service boundary and a read-only capability handshake. The current source additionally supports owned App Group stage creation and cleanup, but does not transfer wheel bytes, execute Python, install wheels, create a venv, or publish a Runtime.

### Bundle and target

- Xcode target: `OfflineRuntimeService`, product type `com.apple.product-type.xpc-service`.
- Embedded product: `Contents/XPCServices/OfflineRuntimeService.xpc`.
- Service bundle identifier: `dev.miladshz.myagent.OfflineRuntimeService`.
- Service entitlements: App Sandbox plus the macOS team-prefixed App Group `<Team ID>.dev.miladshz.myagent.offline-runtime`. It intentionally has no network-client/server, user-selected-file, or automation entitlement. This macOS-specific identifier form is validated against the signing Team ID and does not require App Group registration or a provisioning profile.
- Runner target embeds the XPC product with code-sign-on-copy and depends on the service target.

### Peer identity

The service listener requires a Developer ID / Apple-rooted code signature from the build's Team and accepts only these exact client identifiers:
- Runner: `dev.miladshz.myagent`;
- bundled offline transfer helper: `dev.miladshz.myagent.OfflineRuntimeClient`.

The Runner and helper clients apply the reciprocal requirement to the service identifier `dev.miladshz.myagent.OfflineRuntimeService` and the same Team ID. The helper is embedded at `Contents/MacOS/OfflineRuntimeClient`, carries App Sandbox plus the sandbox-inheritance entitlement, and inherits the Runner's App Group access; its Team ID comes from the signed Runner launch environment. Its fixed CLI accepts only `--transfer-wheelhouse <stage_id>` and `--discard-stage <stage_id>`; request JSON is read from stdin, wheel source paths are derived from the App Group transfer root, and stdout is a bounded status payload. The Backend Python staging adapter copies exact wheel descriptors into that source root and invokes the signed helper, but the installer transaction is not yet wired to it. Team IDs must be exactly ten uppercase alphanumeric characters. Missing/invalid Team ID fails closed; ad-hoc builds do not gain an XPC execution capability.

The implementation uses the public `NSXPCListener.setConnectionCodeSigningRequirement(_:)` and `NSXPCConnection.setCodeSigningRequirement(_:)` APIs. See [Apple NSXPCListener signing requirements](https://developer.apple.com/documentation/foundation/nsxpclistener/setconnectioncodesigningrequirement(_:)) and [Apple NSXPCConnection signing requirements](https://developer.apple.com/documentation/foundation/nsxpcconnection/setcodesigningrequirement(_:)).

### XPC methods and capability response v1

The service exports five bounded methods: `getCapabilities`, `prepareStage(requestData:)`, `writeWheelChunk(requestData:filename:offset:chunk:isFinalChunk:)`, `verifyStage(requestData:)`, and `discardStage(requestData:)`. `getCapabilities` returns a bounded JSON `Data` payload. `prepareStage` requires Worker readiness before creating a private owned App Group stage. `writeWheelChunk` enforces ordered offsets and the declared per-wheel size/digest. `verifyStage` validates the complete wheel inventory, rechecks Worker readiness, and copies the exact verified wheels into a fresh private Worker TMPDIR workspace. `discardStage` removes only a matching request-owned Worker workspace before discarding the matching App Group stage; it remains available when Worker readiness is unavailable.

- `schema_version`: exactly `1`;
- `service`: `managed-offline-runtime`;
- `staging_available`: whether the service can resolve the configured App Group container and verify its root is a real directory using `lstat` (symlink roots fail closed);
- `worker_ready`: true only when the App Group is available, the fixed embedded Worker passes strict static signature/entitlement validation, and its bounded runtime entitlement probe succeeds;
- `execution_enabled`: always `false` until fixed CPython command dispatch, validated output transfer, process lifecycle/cancellation and target-host confinement validation are complete;
- `status`: `app_group_unavailable`, `worker_signature_invalid`, `worker_runtime_probe_failed`, or `worker_verified_execution_disabled` according to the failed/passed preflight boundary.

The Runner decoder uses typed JSON decoding and rejects payloads larger than 4 KiB, unknown schema versions, missing/wrongly typed fields, overlong status values, and any response that advertises execution without a ready worker. The capability handshake has a fixed five-second timeout.

## Explicitly incomplete

The remaining native slice must add:
1. validate that Runner and OfflineRuntimeService resolve the same team-prefixed macOS App Group identifier from `DEVELOPMENT_TEAM` and that the signed entitlements contain that exact identifier;
2. transfer the validated Runtime output back to the existing managed Runtime staging directory with no-follow path validation and atomic publication;
3. expose the fixed Worker command lifecycle through a bounded XPC method, enforce create → install → validate ordering, and implement cancellation/resource lifecycle for install work;
4. add the bundled signed XPC client/Backend adapter and preserve fail-closed error/progress mapping;
5. validate actual inherited sandbox enforcement, network denial, filesystem confinement, Xcode signing, live XPC and wheelhouse installation on supported macOS.

The Worker target, strict static signature check, runtime entitlement probe, owned App Group stage lifecycle, chunked wheel transfer/digest verification, and verified App Group-to-private-Worker workspace copy now exist. The private workspace copy is not command dispatch, proof of network/filesystem policy enforcement, or authorization for package execution.

Until command dispatch, sequence enforcement, output transfer, managed Installer integration and target-host confinement validation are complete, this service supports staging only and is not an execution boundary. The existing managed Diffusers installer must not treat it as one. No package-controlled code may run, and the install/Registry activation gate remains closed.

## Validation status

Source files and Xcode target wiring are committed. Runner Debug/Profile/Release and the service declare the same team-prefixed macOS App Group. The service reports whether its container exists as a non-symlink directory. The current source uses the team-prefixed identifier form; macOS provisioning-profile registration is not required for that form. Earlier Linux parser and plist checks were static checks only. Full macOS type checking, `xcodebuild`, code signing, effective-entitlement inspection, live XPC handshake, network-denial and filesystem-confinement tests have not run.


## Development profile without paid Apple Developer membership (ADR-131; implementation pending)

The production profile remains Team-signed and uses the team-prefixed macOS App Group described above, without App Group provisioning. ADR-131 remains a separate optional ad-hoc local profile design; it is not used by the Team-bound Personal Team configuration:

- It must use ad-hoc signing only for local development and must not claim a Developer Team identity or publisher trust.
- It must retain App Sandbox on the XPC service and the Worker, with the Worker inheriting the service sandbox. Neither target may receive network-client/server or user-selected-file entitlements.
- It must not carry the production App Group entitlement. The service will own its staging directory inside its own sandbox container; Runner will interact only through the existing bounded XPC methods.
- The local XPC peer requirement must bind the exact service/client identifiers and reject unsigned peers. This local identity policy is weaker than Team-bound production verification and MUST NOT be accepted as package-execution authorization.
- The Worker remains probe-only. CPython, pip, wheel installation and all package-controlled execution remain disabled; capability responses must keep execution_enabled=false.
- A local probe/build success does not satisfy production signing, App Group, network-denial, filesystem-confinement or installation gates.

Implementation must add explicit profile selection, no-follow service-container validation and profile-specific tests. The behavior of ad-hoc XPC launch and inherited App Sandbox must be confirmed on the developer's macOS host. If it cannot be proven, fail closed; do not remove sandboxing or add an unsandboxed fallback.

## 2026-12-03 — Run capability handshake from the sandboxed Runner (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The standalone `OfflineRuntimeClient --capabilities` invocation is not a valid launch context from Terminal: that helper carries `com.apple.security.app-sandbox=true` plus `com.apple.security.inherit=true` and expects a sandboxed parent. The developer-reported direct launch stopped in `libsystem_secinit.dylib` with `Reply message: invalid sandbox profile data`, before reaching XPC. This is a helper launch-context failure, not evidence of an XPC service handshake failure.

The diagnostic is now also available as a fixed opt-in argument handled by the signed Runner app process itself. Runner is the sandbox root process, calls the existing bounded `OfflineRuntimeXPCClient.getCapabilities()` directly, writes the existing bounded JSON response to stdout and exits 0; a failed probe writes the fixed `xpc_capability_probe_failed` line to stderr and exits 68. It does not launch the inheriting helper, create a stage, transfer wheels, execute packages or mutate Registry state. An XCTest covers exact argument matching.

After pulling main, perform one Debug build/test and run:

```bash
APP="$PWD/build/macos/Build/Products/Debug/desktop.app"
"$APP/Contents/MacOS/desktop" --offline-runtime-capabilities
```

Do not run `Contents/MacOS/OfflineRuntimeClient --capabilities` directly from Terminal. Capture the Runner command's JSON or fixed error line/exit code. This source change is not locally validated yet; the previously reported Runner XCTest pass predates it. Batch 3 remains PARTIAL/BLOCKED and `execution_enabled=false`.


## 2026-12-03 — RunnerTests macOS XCTest PASS (63/63; XPC EXECUTION STILL DISABLED)

Developer-reported local validation on the macOS host: the Runner scheme's Debug XCTest run completed with `** TEST SUCCEEDED **`. The `RunnerTests` suite executed **63 tests with 0 failures and 0 unexpected failures** (0.063s test execution; 0.073s suite duration). The run covered the current Runner test target, including the XPC protocol, signing-policy, diagnostic and related regression tests present in that target.

This closes the previously pending focused Runner XCTest gate only. It does not establish a successful stage transaction, chunk transfer, stage verification/discard, bounded output transfer, sandbox confinement/network denial, cancellation/timeout behavior, or package execution. The diagnostic invariant remains `execution_enabled=false`; package execution and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

Next validation must separately exercise the real prepare/write/verify/discard lifecycle, bounded output transfer, confinement/negative paths, and cancellation/timeout on the supported macOS host.


### Worker temp-root invariant

The Worker process environment also pins `TMPDIR` to the Service's own `FileManager.default.temporaryDirectory`. This is required because the Worker independently derives the expected private workspace root from its temp-directory context; without the explicit value, the child could resolve a different default temp root. The Worker’s package subprocesses still receive only their command-plan environment, where `TMPDIR` is the workspace-owned `tmp/` directory.


## 2026-12-04 — Runtime output manifest v2 and bounded Helper/Backend receiver (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The Service/StageStore output inventory is now versioned independently as manifest schema v2. Each exact entry contains `path`, `type`, POSIX `mode`, `size_bytes` and `sha256`. Modes are limited to ordinary permission bits, reject set-ID/sticky and group/world write, and require owner-read for files plus owner-read/search for directories. Capturing and rechecking mode alongside device/inode/size/time identity prevents a successful byte digest from losing the executable/readability contract needed to reconstruct a virtualenv.

The signed `OfflineRuntimeClient --collect-runtime-output <stage-id>` path is added for the exact `validate_environment` request. It retrieves the bounded manifest and 256 KiB XPC chunks, revalidates the manifest against the request, and materializes the tree under the Team-bound App Group `offline-runtime-output/<stage-id>/venv` using descriptor-relative no-follow directory/file creation, SHA-256 checks, preserved safe modes and fsync. A 0600 `.owner` marker binds the transfer to request ID, stage ID and bundle fingerprint; the manifest is stored separately as `manifest.json`.

The Backend receiver invokes the signed helper with an exact argument list, validates the bounded helper response and owner marker, rejects duplicate JSON keys/unknown fields/traversal, revalidates the manifest identity and bounds, and walks the actual tree descriptor-relatively to compare exact inventory, ownership, file type, link count, mode, size and digest. Partial output is cleaned only when the exact owner marker matches; unknown/symlinked content is retained rather than followed or destructively removed. The receiver currently returns a verified App Group Runtime path; copying into Installer-owned staging and the existing Installer publication transaction are the next integration slice.

**Gate:** `workerExecutionEnabled=false` and `execution_enabled=false` remain unchanged. The source does not establish live signed-XPC transfer, effective sandbox/network denial, Installer integration, real offline installation or Registry publication. Local macOS build/XCTest and focused Python validation for this new receiver are pending. Batch 3 remains PARTIAL/BLOCKED.

---

## DRX-01 — Diffusers XPC streaming-boundary closure (SOURCE IMPLEMENTED; FOCUSED VALIDATION PASS; LIVE RUNTIME ACCEPTANCE OPEN)

**Objective**

Remove the Backend's direct filesystem dependency on the signed App Group for Diffusers wheel transfer and Runtime Output collection. Reuse the existing signed Runner relay, OfflineRuntimeClient XPC client APIs, Worker staging/output APIs, manifest validation and installation gates. This is a bounded integration correction, not an XPC/Worker redesign.

**Observed failure motivating this batch**

The Backend can inspect the App Group directory metadata but cannot open the directory from its unsandboxed process (PermissionError at open with O_DIRECTORY and O_NOFOLLOW). This is an execution-boundary mismatch, not a POSIX mode defect. Do not change directory permissions or entitlements to make Backend access succeed.

**Target data flow**

- Wheel input: Backend-owned verified wheel sources → Runner stdin stream → sandbox-inheriting OfflineRuntimeClient → existing XPC prepareStage / writeWheelChunk / verifyStage APIs.
- Runtime output: existing XPC runtimeOutputManifest / readRuntimeOutputChunk APIs → OfflineRuntimeClient stdout stream → Runner stdout stream → Backend-owned private temporary output tree, followed by the existing strict manifest/inventory/hash validation.
- Stage cleanup: Backend request → Runner → Helper → existing XPC discardStage.
- Runtime-output cleanup: Backend removes only its own private temporary output tree. No App Group output directory is created or read by Backend.

### Confirmed stream framing

The DRX-01.1 Runner relay and DRX-01.2 Helper use the following byte-level contract:

- Both directions begin with a four-byte unsigned big-endian header length followed by exactly that many JSON bytes. Input request headers are limited to 64 KiB; the output header is the exact validated Runtime Output manifest and is limited to 8 MiB.
- Wheel transfer input then contains the raw wheel bytes concatenated in the exact sorted `request.wheels` descriptor order. Each descriptor's `size_bytes` determines its exact byte range. The aggregate is limited to the existing 2 GiB wheelhouse maximum. Helper reads and forwards at most 256 KiB per XPC `writeWheelChunk` call; XPC StageStore remains authoritative for sequential offsets, exact per-wheel size and SHA-256. EOF must follow the exact aggregate payload; truncation and trailing bytes fail closed.
- Non-transfer commands have no binary input payload and must reach EOF immediately after the JSON header.
- Runtime Output collection emits the four-byte length prefix, the exact XPC manifest bytes, then file contents concatenated in manifest entry order. Directory entries contribute no bytes. Each file contributes exactly its declared `size_bytes`; Helper streams at most 256 KiB per XPC read and verifies the streamed SHA-256 before reporting success. The manifest's existing 8 GiB aggregate file-byte ceiling and 8 MiB manifest ceiling align with Runner's aggregate stdout limit.
- A partial output stream is not a successful result: Helper exits nonzero on any later XPC, length or digest failure. The Backend receiver must discard its own partial temporary tree unless the complete stream and all manifest/file checks succeed.

**Bounded task list**

| Task | Name | Scope / completion condition |
|---|---|---|
| DRX-01.1 | Runner streaming relay | Extend the existing fixed-command Runner relay to parse a bounded request envelope and concurrently pump stdin to Helper while draining stdout/stderr. Preserve fixed command allowlist, exact stage-ID validation, timeout, cancellation/termination, output bounds and fail-closed behavior. |
| DRX-01.2 | Helper stream adapter | Adapt existing transfer and collection commands to consume/produce the stream and call the existing XPC APIs. Do not replace XPC staging, chunk verification, manifest generation or Worker logic. Remove App Group file staging/materialization from these two data paths only. |
| DRX-01.3 | Backend stream integration | Replace App Group directory open/copy/read operations in transfer_wheelhouse and collect_runtime_output with Runner streaming. Keep wheel source inspection, request/response validation, manifest validation and Installer-facing result semantics. Store received output only in Backend-owned private temporary storage. |
| DRX-01.4 | Focused regression coverage | Extend the existing Backend and Runner test suites for successful bidirectional streaming, malformed/truncated framing, bounds, hash/manifest rejection, EOF, timeout, cancellation, helper failure and cleanup. Add a regression proving these Backend paths do not open the App Group. |
| DRX-01.5 | Contract/docs and delivery | Update this contract and the relevant architecture/context/changelog records to match implemented behavior. Provide focused local validation commands; record PASS in Validation Log only after developer-reported evidence. Commit the bounded batch on main. |

**Implementation boundaries / invariants**

1. Before editing, re-read the current implementations and tests for diffusers_offline_xpc_stage.py, Runner AppDelegate.swift, OfflineRuntimeClient.swift, OfflineRuntimeService.swift, OfflineRuntimeStageStore.swift, Worker protocol, and this contract. The current repository code is authoritative.
2. Reuse existing XPC methods and existing protocol limits wherever they satisfy the stream. Introduce only the minimum framing needed to distinguish the bounded control envelope from the binary payload; specify exact framing and limits in code/tests and this document when confirmed.
3. No unbounded whole-payload buffering. Stream in bounded chunks and apply aggregate input/output limits before accepting data.
4. Preserve SHA-256, exact wheel inventory, manifest identity, safe relative paths, file type/mode/size checks, no-follow semantics, ownership and link-count checks already enforced by the current contract.
5. Keep Runner's stdout/stderr concurrently drained to avoid pipe deadlock. A pipe overflow, malformed frame, unexpected EOF, timeout or cancellation must terminate the operation and fail closed.
6. Keep fixed commands and argument allowlists. No arbitrary command, path, environment, entitlement or sandbox relaxation; no direct Helper launch from Backend.
7. Do not weaken consent consumption, capability recheck, Worker execution gates, network restrictions, installation transaction or Registry publication policy.
8. Preserve caller-facing result types and Installer integration unless repository inspection proves a narrowly scoped contract adjustment is required.
9. Do not claim real macOS XPC/install acceptance from unit tests alone.

**In scope files**

- desktop/macos/Runner/AppDelegate.swift
- desktop/macos/RunnerTests/RunnerTests.swift
- desktop/macos/OfflineRuntimeClient/OfflineRuntimeClient.swift
- desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift (shared framing primitives)
- backend/agent/inference/diffusers_offline_xpc_stage.py
- backend/agent/inference/diffusers_offline_xpc_stage_tests.py
- This document and the directly relevant project context/changelog records.

Additional files may be changed only when the inspected call graph or shared protocol requires it; unrelated refactoring is excluded.

**Acceptance criteria**

- Backend transfer and collection paths never open, enumerate, create, read or delete App Group files/directories.
- Wheel bytes reach the existing XPC stage through Runner and Helper streaming; XPC verification remains authoritative before install.
- Runtime output reaches Backend through Runner streaming and is reconstructed only in Backend-owned private storage after strict validation.
- Stage discard remains XPC-owned; Backend cleanup is limited to Backend-owned temporary files.
- Existing security, bounds, cancellation, timeout and fail-closed invariants remain intact.
- Focused Backend unittest/Ruff/compile checks and macOS Runner XCTest/build pass on the developer's local machine.
- Actual signed Runner/Helper XPC smoke and a real Diffusers installation remain separate runtime acceptance evidence; they are not inferred from source tests.

**Status:** DRX-01.1 through DRX-01.4 source implemented; DRX-01.5 contract/documentation sync completed. DRX-01.1 Runner XCTest and DRX-01.2 Runner scheme build/XCTest have developer-reported PASS evidence in the Validation Log. DRX-01.3/DRX-01.4 Backend focused unittest/Ruff/compileall have developer-reported PASS evidence in the Validation Log, including the latest 21-test integration selection. The signed end-to-end stream and real Diffusers installation remain unvalidated.

### DRX-01.1 — Runner streaming relay (SOURCE IMPLEMENTED; RUNNER XTEST PASS, DEVELOPER-REPORTED)

The Runner relay now accepts a four-byte big-endian length-prefixed, bounded JSON request header followed by an optional binary payload. It validates the header length, request schema/stage identity/timeout and command-specific payload bounds before launching the fixed signed Helper. Wheel input is forwarded in bounded 64 KiB reads and must match the aggregate declared wheel sizes exactly (maximum 2 GiB); non-transfer commands accept no payload. Helper stdout is streamed directly to the Backend-facing stdout without whole-response buffering, with an aggregate cap derived from the existing 8 GiB Runtime Output and 8 MiB manifest limits plus the bounded response envelope. stderr remains concurrently drained and capped at 4 KiB. Existing Team ID, App Group, helper path/signature, command allowlist, stage-ID, timeout and process-termination checks remain enforced.

This is DRX-01.1 only. The focused Runner scheme XCTest completed with developer-reported `** TEST SUCCEEDED **`; see `docs/history/VALIDATION_LOG.md`. It does not validate the Helper or live signed-XPC transfer. No runtime acceptance or full DRX-01 completion is claimed.


### DRX-01.2 — Helper stream adapter (SOURCE IMPLEMENTED; RUNNER SCHEME XTEST PASS, DEVELOPER-REPORTED)

Reworked `desktop/macos/OfflineRuntimeClient/OfflineRuntimeClient.swift` to consume the Runner's four-byte big-endian framed request instead of reading a whole unframed JSON stdin body. For `--transfer-wheelhouse`, it validates the decoded request and stage ID, calls the existing XPC `prepareStage`, reads each declared wheel sequentially in bounded chunks (at most the existing 256 KiB XPC chunk size), calls `writeWheelChunk`, requires exact EOF after the descriptor inventory, then calls `verifyStage`. Any failure after stage preparation attempts the existing XPC `discardStage`; StageStore remains authoritative for offsets, sizes, inventory and SHA-256.

For `--collect-runtime-output`, Helper requires empty stdin after the framed request, retrieves and validates the existing XPC manifest, emits a four-byte big-endian manifest length plus the exact manifest bytes, then streams file contents in manifest order using the existing `readRuntimeOutputChunk` API. It verifies each file's SHA-256 while streaming and emits no App Group staging tree. The old Helper-side `openSourceStage`, `openOutputStage`, transfer-directory creation, output materialization and cleanup code has been removed. No XPC method, Worker implementation, entitlement or sandbox policy was changed.

The shared `OfflineRuntimeStreamProtocol` in `OfflineRuntimeWorkerProtocol.swift` now owns bounded frame-length/prefix helpers and exact aggregate wheel-payload calculation; RunnerTests cover big-endian framing limits, output-header limits, exact declared wheel inventory and the no-wheel command case.

**Source commits:** Helper adapter `cfa41ac3b135a71326e5a61f99d95b9e8cca5759` plus cleanup `c6ad8e12e6c3c6102527c43fb3d955b8ddbed367`; shared framing primitives `6a49c9f9ee57093aec9f91a32b71aeca522289f3`; RunnerTests regressions `b6ce73bd088a3a91a94da13735e12794dfc7ed1a`.

**Validation:** developer-reported macOS Runner scheme build/XCTest completed with `** TEST SUCCEEDED **`, including the shared framing and exact wheel-inventory regressions; see `docs/history/VALIDATION_LOG.md`. This confirms the Runner scheme build and focused XCTest only. Signed Runner→Helper→XPC streaming and real Diffusers installation remain separate acceptance gates. DRX-01.3 Backend integration is source implemented; its local validation remains pending.

 
### DRX-01.3 — Backend stream integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Replaced the Backend App Group filesystem transfer path with a bounded Runner stream. transfer_wheelhouse retains no-follow wheel source inspection, per-wheel SHA-256, exact sorted inventory and request identity, then streams a four-byte big-endian request frame followed by wheel bytes in descriptor order. Source files are re-opened no-follow and rechecked for device/inode/size/mtime/ctime and digest while streaming. The aggregate wheelhouse is rejected above 2 GiB before Helper launch. Backend no longer creates, opens, enumerates or deletes App Group wheel staging.

The Runner invocation now uses concurrent bounded stdin/stdout/stderr pumps so large wheel input and Runtime Output do not require whole-payload memory buffers or deadlock on full pipes. Request headers remain capped at 64 KiB; helper stderr remains capped at 4 KiB; stdout is bounded by the existing 8 GiB Runtime Output + 8 MiB manifest envelope. Timeout, cancellation, process-group termination, fixed Runner command/argument policy and fail-closed handling are retained.

collect_runtime_output receives the framed manifest and manifest-ordered file bytes through a disk-backed temporary spool capped at the existing aggregate output and manifest limits. It validates the exact manifest identity/schema/path inventory, reconstructs only into a Backend-owned private temporary directory, creates paths descriptor-relatively with no-follow semantics, verifies exact per-file size/SHA-256 and rejects truncation/trailing bytes. The deterministic private output root is bound to the request ID and an owner marker; cleanup removes only that exact Backend-owned tree. The returned runtime_path now points to the Backend temporary venv, preserving the Installer-facing path result. No App Group output directory is read, created or removed by Backend.

Focused regression source now covers successful streamed wheel transfer, no App Group open, helper-failure stage discard, private Runtime Output reconstruction/modes, traversal rejection, truncated file cleanup, and partial Helper failure cleanup. Runner/XPC/Worker APIs and entitlements were not changed by DRX-01.3.

Developer-reported post-fix local validation from `backend/`: focused unittest **18 tests, OK**; targeted Ruff **All checks passed!**; compileall completed with no diagnostics. No ResourceWarning appeared in the revalidation. This closes the DRX-01.3 focused Backend unittest/Ruff/compileall gate only. Signed Runner→Helper→XPC streaming smoke and a real Diffusers installation remain separate, unvalidated runtime acceptance gates. See `docs/history/VALIDATION_LOG.md`. Source commits include 37118b1af35a612bdfd93a29d6059d33ed332634, 3987b10d40328b2018c3026cf8ce4ff7b349f159, e3333fc93717ee6699d4c015c79a8dccd056c89a, 0f76427c6043cafeb54600058def14de0449b35c, ac0216a4502c3a7aae02ad11bc930c0644646a32, and follow-up bounds/fixture hardening commits. This does not establish signed Runner→Helper→XPC streaming or a real Diffusers install.


### DRX-01.4 — Focused regression coverage (SOURCE IMPLEMENTED; BACKEND FOCUSED VALIDATION PASS, DEVELOPER-REPORTED)

Added Backend regressions for truncated Runtime Output frame prefixes, per-file SHA-256 mismatch, and unexpected trailing stream bytes. Each negative case asserts that collection fails closed and removes only the request-owned Backend temporary output tree. Existing focused tests continue to cover successful bidirectional streaming, the no-App-Group-open invariant for both transfer and collection, helper failure and XPC stage discard, manifest/path traversal rejection, truncated file payload, partial-output cleanup, timeout and cancellation. RunnerTests already cover bounded big-endian framing, command-specific input bounds/exact EOF, wheel inventory framing, and inclusive output limits.

Focused local validation commands (run from `backend/`):

```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

Developer-reported local result: **21 unittest tests, OK**; targeted Ruff **All checks passed!**; targeted compileall completed without diagnostics. The result closes the focused Backend regression/lint/compile gate for DRX-01.4. Runner scheme build/XCTest remains a separate macOS validation command; signed end-to-end XPC transfer and real installation remain separate runtime acceptance gates. See `docs/history/VALIDATION_LOG.md`.

### DRX-01.5 — Contract, architecture/context sync and delivery (DOCUMENTATION COMPLETE)

The implementation and source-level validation state for DRX-01.1 through DRX-01.4 is now reflected in this contract and the project records:

- Backend wheel transfer and Runtime Output collection use the bounded Runner/Helper stream; Backend owns and cleans only its private Runtime Output staging tree.
- The Runner remains the only launcher of the sandbox-inheriting OfflineRuntimeClient. Existing XPC StageStore/Worker validation remains authoritative.
- The 21-test Backend regression selection, targeted Ruff and compileall are developer-reported PASS evidence in `docs/history/VALIDATION_LOG.md`. Runner scheme/XCTest PASS evidence for the framing/relay work is also recorded there.
- Focused local commands are the DRX-01.4 commands above and the Runner command recorded under DRX-01.1/01.2.

**Delivery boundary:** DRX-01.5 closes contract/documentation synchronization and source-batch delivery. It does not claim a signed end-to-end Runner→Helper→XPC transfer, successful real Diffusers installation, Runtime activation, or Release/Profile Worker execution. Those remain separate runtime acceptance gates and execution remains fail-closed under the existing capability policy.


### DRX-01.6 — Bounded XPC Helper diagnostics (SOURCE IMPLEMENTED; BACKEND UNIT VALIDATION PASS, DEVELOPER-REPORTED)

The Backend XPC stage adapter drains Helper stderr while retaining no more than 4 KiB. On a stream-write failure, it maps only recognized fixed Runner/Worker tokens to allowlisted diagnostic codes; arbitrary paths and free-form stderr are not surfaced. Regression coverage verifies recognized token mapping and rejection of path/free-form values. The test fixture was corrected to provide actual newline bytes.

Developer-reported focused macOS validation from `backend/`: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v` — **22 tests, OK** in 7.124s. This closes the focused Backend adapter unittest gate only. It does not establish a live signed Runner→Helper→XPC session, real Worker package installation, network-denial under package traffic, Registry activation, Diffusers/Torch imports, MPS inference or image generation. See `docs/history/VALIDATION_LOG.md`.


**Additional static validation:** developer-reported targeted Ruff (`ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py`) returned `All checks passed!`; targeted `compileall` completed without diagnostics. Together with the 22-test unittest result, the focused Backend adapter unit/lint/compile gate is PASS. This does not change the live-runtime acceptance boundary above.

## 2026-12-07 — Direct PyPI Diffusers no longer uses the XPC Worker

The primary in-app Direct Upstream PyPI Diffusers Install route now runs through the local Backend interpreter. It does not call this document's Runner/OfflineRuntimeClient/XPC Service/Worker transport, and its readiness contract is backend_readiness_code. Therefore the XPC Worker sandbox-inheritance, no-network-client entitlement and parent-signature checks are not part of the Direct PyPI installation execution path.

The XPC implementation remains a separate native capability and may still be used by the distinct offline-bundle transfer/install source strategy. Do not interpret the Direct PyPI change as disabling macOS App Sandbox for the Desktop application or weakening unrelated XPC peer authentication. For Direct PyPI, the explicit trade-off is that package-controlled installation code runs as a child process of the local Backend without the Worker sandbox/network-denial boundary. Exact reviewed wheel hashes, Backend process timeout/cancellation, managed staging and Registry publication protections remain in force. Local validation and a live installation retry are pending.

---

## 2026-12-13 — Managed CPython download-cache lifecycle

The macOS packaging script now stores the pinned CPython archive in a persistent cache under Xcode's `DERIVED_FILE_DIR`, outside the package staging directory that is recreated on every build. Cache reuse still requires the exact pinned file size and SHA-256. Cache-root symlinks and non-regular archive entries fail closed. Cache misses use unique same-directory temporary files, verify the downloaded size and digest, and atomically publish the archive; failed downloads or integrity checks remove the temporary file. The extracted runtime remains in the per-build package staging directory and is copied/signed into the XPC Service bundle as before.

This is a packaging-cache correction only. It does not change the pinned CPython artifact, extraction validation, signing, XPC capabilities, Worker execution policy or Runtime readiness. Target-macOS Xcode validation is pending.


## 2026-12-13 — Managed CPython packaging phase: first successful Release Xcode run

The developer-reported Release `ComfyUIIsolationTests` build completed with **TEST SUCCEEDED**, including the `Package Python Backend` build phase. This confirms that the updated packaging script completed in that Xcode build after the cache was moved outside the recreated package staging directory. The report does not separately establish a cache hit on a subsequent invocation, inspect the cached archive's on-disk size/digest, or validate the signed XPC Service at runtime. Those remain distinct checks; no Worker readiness or production execution capability is inferred.
