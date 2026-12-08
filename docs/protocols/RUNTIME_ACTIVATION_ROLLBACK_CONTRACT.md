## 2026-12-08 — Install-time stable-diffusion.cpp activation; manual Desktop panel retired (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop Managed Runtime Activation panel and its manual Activate/Roll back controls have been removed. The Backend's generic activation API/controller remains available for existing signed-manifest Runtime lifecycles; this UI removal does not silently broaden that controller's trust profile.

The stable-diffusion.cpp direct-upstream installer now owns its narrow activation lifecycle: after official-release acquisition and archive/provenance validation, it executes the staged `sd-cli --help` through the existing bounded `RuntimeProbeRunner` (shell-free, explicit minimal environment, 10-second timeout and bounded stdout/stderr), verifies the Wan CLI option surface used by the adapter, then registers and activates the exact release with the Registry's atomic `set_active` transaction. A probe failure publishes neither a registry record nor an active-state change. A successful activation persists in the Managed Runtime Registry and is reflected by the Bundled Inference Engines card using the exact record's `active` field.

This probe proves that the binary starts and advertises the required CLI options; it is not a model-load test or real video-generation smoke. The local SHA-256 binds downloaded bytes to the acquisition record. When GitHub supplies a publisher digest it is compared; when absent, publisher authentication remains unverified. Local Backend/Flutter tests, formatters, analyzer, macOS Debug launch and real Wan generation remain pending.

---

## 2026-12-08 — Runtime Activation visibility and fail-closed eligibility

The Desktop always renders the Managed Runtime Activation panel when entering System & Inference Engines, including when the activation-status endpoint is unavailable. Installed inventory remains visible independently. Each installed runtime row shows an Activate control, but it is enabled only when the Backend status response includes the exact same runtime_id/version pair in its activation profile. Missing controller/startup recovery and runtimes outside the configured profile are shown as explicit disabled reasons; the UI never treats registry inventory as activation authorization.

Current Backend release composition still restricts the primary activation profile to llama.cpp-cli or ollama and requires a fresh trusted candidate plus signed, exact-artifact health/capability probe policy. The stable-diffusion.cpp direct-upstream installer is not thereby activation-enabled. Until a reviewed activation profile and probe policy for stable-diffusion.cpp are provisioned, its visible Activate control remains disabled. No registry flag, active pointer, or probe policy is fabricated by this UI change.

Desktop widget regression coverage added for unavailable status, exact identity eligibility, unsupported profile and already-active state. Local Flutter formatter/tests/analyzer and packaged macOS UI validation have not been run in the source-edit environment; no PASS is claimed.

## Batch 06 — Signed Runtime Probe argument validation evidence (PARTIAL PASS; Ruff rerun pending)

Developer-reported focused callback suite after adding policy-construction checks: **18 passed, 11 subtests passed in 3.36s**. Targeted compileall completed without reported errors. Ruff identified an `I001` import-formatting issue in the test module; the import was reformatted in commit `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`. Final Ruff confirmation is pending. Batch 06 remains OPEN; this evidence does not establish Windows-native or release/package/inference acceptance.

---

## Batch 06 — Signed Runtime Probe argument validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The `RuntimeProbePolicy` constructor now enforces the bounded runner's argument contract before accepting a release-owned policy: at most `MAX_ARGUMENTS`, non-empty strings, no NUL, strict UTF-8 encoding, per-argument byte bounds and aggregate byte bounds. This makes the typed policy boundary independently fail-closed rather than relying only on the runner's final pre-process validation. Environment validation remains independently enforced at the policy boundary and by the runner.

Source commits: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; regression commits: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`. Focused local pytest, compileall and Ruff validation are pending. See `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — Runtime Probe callback focused re-validation (macOS; DEVELOPER-REPORTED)

The current Runtime Probe callback regression suite was rerun locally from `backend/`: **17 passed, 6 subtests passed in 2.64s**. Targeted compileall completed without reported errors and targeted Ruff returned `All checks passed!`. This supersedes the earlier 14-test callback-suite result. The evidence is limited to callback resolution on macOS; it does not establish Windows-native execution, signed production trust/probe configuration, packaged Runtime acceptance, concurrent path-replacement race resistance, or real inference. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — Runtime Probe nested package-path symlink rejection (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

The independent Runtime Probe callback resolver now validates the complete relative executable path from the canonical managed Runtime Root. It checks every component in both RuntimeRecord.package_directory and RuntimeRecord.entrypoint; a symlinked ancestor of a nested package directory is rejected even when the final package-root path itself is not a symlink. This complements the Activation manager's component-wise managed-path validation and prevents the callback boundary from accepting a redirected package path.

Source commit: 006a2f42fbb403e43408824feb829b795eb42551; regression: 0457e632ee53a258b14cc15838ad353b6f543761. Developer-reported focused macOS validation: 14 passed, 2 subtests passed; targeted compileall and Ruff passed. See docs/history/VALIDATION_LOG.md.

This rejects static symlink components only; concurrent path-replacement races and general external-writer interference remain outside the guarantee.

---

## Batch 06 — reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Runtime Activation's managed-path resolver and Runtime Probe callback resolution now inspect each path component between the managed Runtime Root and the package entrypoint. A symlinked package directory or intermediate directory is rejected even if the final resolved path remains inside the Runtime Root. Regressions cover an internal symlinked `bin` directory at both boundaries.

Source commits: Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`. Test commits: `c848e683f0160e451ba9551598eeee743ce33b87`; `f705aabd66c9de7278005dd0d2e6b340bd2c5865`. Developer-reported focused macOS validation: **37 passed, 2 subtests passed in 3.04s**, targeted compileall completed without reported errors and targeted Ruff returned `All checks passed!`; see `docs/history/VALIDATION_LOG.md`.

This rejects static symlinked components but does not eliminate concurrent path-replacement races or provide general protection against external writers. Windows-native, packaged Runtime and real inference acceptance remain separate open gates.

---

## Batch 06 — completed startup recovery API prerequisite (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The authenticated runtime activation API now requires both an injected controller and a successful startup recovery result before serving status, activation or rollback operations. Accepted recovery states are exactly `active`, `rolled_back` and `deactivated`. Missing, `not_configured`, `not_run`, `failed` or unknown recovery state returns HTTP 503 with `RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE`. A configured controller alone is not evidence that durable pointer/registry reconciliation completed.

The Backend initializes recovery state explicitly to `not_configured`; the lifespan recovery hook replaces it only after a valid terminal result. This protects deployments and tests where ASGI lifespan execution is absent or interrupted and prevents accidental use of a controller before recovery. It does not configure production trust/replay inputs, provision probes, change ADR-066 app-bundle inference precedence or claim packaged acceptance.

The same activation/recovery hardening also requires backup snapshot `schema_version` to be an actual integer (not a boolean, despite Python's `bool` subclassing `int`) in explicit rollback and the `rollback_available` status calculation. Recovery already applied this exact-type check; rollback and status now use the same rule. Regressions cover boolean schema values in recovery, explicit rollback and availability.

Regression coverage verifies that status, activate and rollback all fail closed for missing or nonterminal recovery states. Source committed; local validation is pending. See `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — startup recovery lifecycle gate (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend lifespan delegates managed-runtime recovery to `recover_runtime_activation_at_startup(app)`. A configured controller's synchronous `recover()` runs through `asyncio.to_thread`, so bounded probe execution does not block the event loop. Startup records a separate recovery status: `active`, `rolled_back`, `deactivated`, `not_configured` or `failed`.

Only the three manager terminal results (`active`, `rolled_back`, `deactivated`) are accepted as successful configured recovery. Missing recovery method, raised exception or any unexpected return value sets `runtime_activation_recovery_error`; the existing API gate then returns 503 for runtime lifecycle operations. An unconfigured controller is reported explicitly as `not_configured` and does not imply managed runtime readiness.

Focused regressions cover the unconfigured path, missing method, each valid result, worker-thread execution, exception, invalid result and missing app state. The API regression verifies invalid recovery results remain fail-closed. Local validation is pending; see `docs/history/VALIDATION_LOG.md`.

## Batch 06 — exact-artifact release-owned probe callbacks (SOURCE COMMITTED; VALIDATION PENDING)

`RuntimeProbeCallbacks` adapts the bounded process runner to the activation manager's `HealthCheck(Path)` and `CapabilityProbe(Path)` callback contracts. It resolves the executable to exactly one installed `RuntimeRecord` under the managed runtime root and obtains a `RuntimeProbePolicy` from a release-owned lookup. The policy is bound at the application layer to the full artifact context through exact record-identity equality: runtime ID/version/target, package digest, manifest sequence/digest and candidate fingerprint.

The policy provides separate explicit argument vectors for health and capability checks, a bounded timeout and explicit environment. Health succeeds only on process exit code zero. Capability output must be strict UTF-8 JSON containing an array of unique capability identifiers, capped at 64. Missing policy, identity mismatch, ambiguous executable mapping, nonzero capability exit, malformed output or runner failure is fail-closed.

This adapter does not choose llama.cpp flags, infer capability semantics, or load policy from Desktop/HTTP. Release bootstrap must supply the policy lookup. It is not currently the production default. Local validation is pending; see `docs/history/VALIDATION_LOG.md`. A Windows Job Object process-tree supervisor is now source-implemented, with native Windows acceptance still pending; OS-level sandboxing and aggregate process-tree resource quotas remain separate gaps.

## Batch 06 — bounded process execution primitive (FOCUSED LOCAL VALIDATION PASS)

`backend/agent/inference/runtime_probe_runner.py` provides shell-free bounded probe execution and dispatches by platform. POSIX starts a new session, applies the supported per-process CPU/memory limits, bounds arguments/environment, timeout (maximum 30 seconds), output (64 KiB per stream) and concurrency (two probes), and terminates the process group on timeout, output overflow, or primary-process exit. The primary-exit cleanup is important when a descendant inherits stdout/stderr and would otherwise keep the pipes open until the deadline. Windows delegates to `WindowsJobProcessRunner`, which creates the process suspended, assigns it to a kill-on-close Job Object before resume, bounds output/time and terminates remaining job processes when the primary exits. Windows CPU and committed-memory limits are per-process; they are not aggregate job quotas.

This is not a default llama.cpp probe policy and is not yet wired into `RuntimeActivationController` without release-owned signed policy. It is not an OS sandbox and does not provide aggregate process-tree CPU/memory quotas, packaged trust/replay provisioning, or model-backed inference evidence. The POSIX primary-exit descendant regression is source-committed and has focused developer-reported macOS validation (13 passed, 5 skipped; targeted compileall and Ruff passed). The skipped tests are not Windows-native acceptance evidence. Windows-native Job Object tests still require a Windows host. See `docs/history/VALIDATION_LOG.md`.

## Focused validation update — shared installer publication transaction (2026-11-21)

The installer now participates in the same advisory transaction lock as registry mutation and activation/rollback/recovery for final package publication and registry commit, while downloads/extraction remain outside that lock. The focused local suite passed **73 tests and 11 subtests**; targeted compileall completed without errors and Ruff returned All checks passed!. The lock guarantee remains cooperative among MYAGENT processes; external writers and interrupted-install crash recovery are not covered. See docs/history/VALIDATION_LOG.md.

## Cross-process transaction serialization — 2026-11-21 (FOCUSED LOCAL VALIDATION PASS)

- `backend/agent/inference/runtime_file_lock.py` provides a shared application-state-root advisory lock for cooperating Backend processes. POSIX uses `flock`; Windows uses the platform byte-range lock. The lock is reentrant within a thread and guarded by a process-local reentrant mutex.
- ManagedRuntimeRegistry mutations (`register`, `register_many`, `set_active`) acquire this lock before read-modify-write. RuntimeActivationManager activation, rollback and recovery hold the same lock across the complete pointer/registry transaction. Controller status takes it while collecting its snapshot.
- The lock file is `.managed-runtime.lock` in the already-existing application state root. First mutation/activation creates it with private POSIX permissions; read-only construction and listing do not create it. Symlink, non-regular and multiply-linked lock files are rejected.
- This serializes cooperating MYAGENT processes only. It is advisory and does not protect against external writers that bypass the lock. It does not make installed package directories immutable against external modification.
- Source commits: lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`, byte initialization `1a09933f02abf293ddda79a7e88d9ecafa2d352b`, import corrections `b3be69ffc521a1b514ceb1fc4fa1625b8b24f345`, `06bc132d2283f339a26857476d8c62da3d8b880e` and `d72f83d37a89b2fae66e6f811f87161de4372daf`, registry integration `93439eeef42a959e8448d780d5ff14c035175e34`, activation integration `7d6b4468c702adeafa4f32104e12183154b0596f`, controller status `df8830070a2e83cd3bad349214dc933cb85f870a`, tests `1f3f62659edf203377caf44b399d5a37132a98d8` and `73be612604a73d4bacfd300a1fdde533706f616a`.
- Developer-reported focused validation: **68 pytest tests and 11 subtests passed**; targeted compileall completed without errors; Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.

## Cross-process installer publication serialization — 2026-11-21 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The installer uses a separate `.managed-runtime-install.lock` for its complete lifecycle, protecting shared resumable archive/sidecar paths and staging from concurrent cooperating installers. Recursive same-thread installer entry is rejected.
- The installer does not hold `.managed-runtime.lock` during network download or extraction. It acquires the same `.managed-runtime.lock` used by registry mutations and activation/rollback/recovery only for final immutable directory publication, registry identity reconciliation, `register_many` and failure cleanup. User-supplied progress/checkpoint callbacks execute outside this transaction lock.
- Lock order is installer lock then runtime transaction lock. The independent lock domains allow activation/status/rollback to continue during download while preventing pointer/registry transactions from observing a partially published install.
- This guarantee is advisory and applies only to cooperating MYAGENT processes. It does not cover external writers or provide crash recovery for interrupted staging/commit. Source commits and local validation commands are recorded in `docs/history/VALIDATION_LOG.md`; local pytest, compileall and Ruff validation are pending.

## Bounded capability probe evidence — 2026-11-21 (FOCUSED LOCAL VALIDATION PASS)

- The activation manager enforces the Runtime Manifest Contract v2 capability bound of 64 entries on probe results and required-capability inputs.
- Every capability ID returned by the release-owned probe or supplied from signed package metadata must match the manifest identifier grammar (1–128 ASCII letters/digits/dot/underscore/hyphen; first character alphanumeric). Duplicate required IDs are rejected.
- Invalid or oversized evidence fails before active-pointer publication. This validates the callback result contract only; it does not implement or certify a concrete platform probe, timeout, process sandbox, or llama.cpp CLI invocation.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, malformed-input hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, non-string regression `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- User-reported local validation: **60 passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff **All checks passed!**


- The activation manager now enforces the Runtime Manifest Contract v2 capability bound of 64 entries on probe results and required-capability inputs.
- Every capability ID returned by the release-owned probe or supplied from signed package metadata must match the manifest identifier grammar (1–128 ASCII letters/digits/dot/underscore/hyphen; first character alphanumeric). Duplicate required IDs are rejected.
- Invalid or oversized evidence fails before active-pointer publication. This validates the callback result contract only; it does not implement or certify a concrete platform probe, timeout, process sandbox, or llama.cpp CLI invocation.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, malformed-input hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, non-string regression `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- Focused local pytest, compileall and Ruff validation are pending.


## Explicit release composition hook — 2026-11-21 (FOCUSED LOCAL VALIDATION PASS)

- backend/agent/inference/runtime_activation_composition.py builds the activation manager, exact installed-closure resolver and controller using the consent provider's existing trust/replay context and exact candidate lookup. Manager and resolver share the same ManagedRuntimeRegistry instance.
- RuntimeConsentCandidateProvider.activation_storage() initializes only the release config and opens the existing replay checkpoint. It performs no manifest fetch, replay provisioning or managed-directory creation.
- main.py exposes configure_release_runtime_activation(target, health_check, capability_probe). Release bootstrap must call it before Backend lifespan startup and supply the host target plus bounded, non-shell, release-reviewed callbacks. No generic llama.cpp CLI command, capability mapping or timeout is invented.
- Composition rejects missing release configuration/checkpoint, unsafe storage, missing callbacks, late post-startup configuration and replacement of an existing controller. Ordinary startup still leaves the controller unset; if explicitly configured, existing lifespan recovery runs before serving requests.
- This hook does not alter ADR-066 app-bundle inference selection and does not itself prove that the supplied callbacks are production-safe. Packaged probes, trust/replay provisioning, model-backed smoke tests and release acceptance remain open.
- Source commits: composition 970b0c4361b5d40f970089ac64ec2a97394f33fe; provider accessor d6e0e2e9a14bad30600a2c4770a93164afdd76ff; main hook/lifecycle 9db699b8feada4d62f2cb33713cdae320a513587 and 58de6e38a984490975a8c22820fed17eb7da5b03; tests 7d82e67d9196d04814e42904c154ffb34b4e50d9 and 08e07eaef4d8f314cf0a20b238ecd57924ebd0a6.
- User-reported focused local validation passed: **56 tests + 11 subtests**, targeted compileall without reported errors, and targeted Ruff (`All checks passed!`). Exact commands are in docs/history/VALIDATION_LOG.md.

## Trusted candidate lookup bridge — 2026-11-21 (FOCUSED LOCAL VALIDATION PASS)

`RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` is the activation controller's release-owned candidate lookup adapter. It synchronously resolves the current signed manifest through the same provider-owned `RuntimeAcquisitionConfig`, `RuntimeManifestReplayStateOwner.open_existing()` checkpoint, signature verifier, host target detector and `TrustedRuntimeCatalogResolver` used by consent review. It returns only an exact runtime ID/version candidate with complete review metadata. It never creates replay state. Missing/invalid release config, missing/corrupt checkpoint, manifest verification failure or an absent exact candidate fails closed.

The adapter does not itself enable activation: `main.py` still leaves `runtime_activation_controller` unset, and health/capability probes remain release-owned and unconfigured. The macOS signed App Bundle inference path remains isolated under ADR-066. Source commits: implementation `6ca496acbac1372afe73b11d0a28d58e56709c5f`; Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`; test import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`; tests `aeecc99ac672b871b0bc94ed966ea357a1d27140`. User-reported focused local validation: 41 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!` after correction commit `94b71f6d467f47605714cba8261576949adb6946`. See `docs/history/VALIDATION_LOG.md`.

---

### Routing-boundary regression lint corrections — 2026-11-21

The focused bootstrap regression now uses a valid newline-terminated managed active pointer and executable fixture, ensuring the app-bundle precedence assertion is tested against a valid competing managed candidate. `RuntimeRegistry.SUPPORTED_PLATFORMS` is annotated with `ClassVar[set[str]]`, and test imports are ordered per Ruff. Source commits: `163b44c2da68729684b0cc3d0fd254fa73859fda`, `499b6389e5b16c82b3ddf3ea389766da8f19485a`. The user-reported post-fix rerun passed: 8 bootstrap tests, targeted compileall and targeted Ruff (`All checks passed!`).

## Batch 06 integration boundary — managed activation versus bundled inference

When `MYAGENT_APP_BUNDLE_PATH` is present, `build_runtime_registry()` resolves the engine exclusively from `Contents/Frameworks/InferenceEngines/llama-cli` inside that app bundle. It does not fall through to `MYAGENT_LLAMA_CPP_EXECUTABLE`, `MYAGENT_MANAGED_RUNTIME_ROOT`, or the app-state managed-runtime pointer. This is required by ADR-066: a managed activation pointer must not replace the signed bundled engine in the Desktop-launched macOS application. The unbundled development composition may still resolve the managed active pointer, which remains subject to the existing path and pointer validation.

The managed activation controller therefore owns installed-runtime lifecycle state, but it is not itself proof of Native Inference readiness and must not be used to bypass the bundled-runtime verifier or model-backed generation gate. A routing regression test covers precedence when both a bundle and a different managed runtime are configured. Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`; focused local pytest (8 passed), compileall and Ruff passed.
# UMRMP Batch 06 — Runtime Activation, Health Check, Rollback & Recovery Contract

**Status:** Activation primitive, fail-closed API/Desktop integration, exact-closure controller and trusted-candidate provider adapter are source-committed on `main`; focused local validations have passed for those slices. The explicit release composition hook is source-committed and its focused local validation passed: 56 tests + 11 subtests, targeted compileall and targeted Ruff. Production bounded non-shell probes, packaged trust/replay provisioning, packaged runtime acceptance and real inference remain open.

**Concurrency amendment — 2026-11-21 (FOCUSED LOCAL VALIDATION PASS):** `RuntimeActivationController` serializes status, activation, rollback and recovery. Status acquires the controller lock and manager transaction lock while reading inventory, active identity, rollback availability and recovery marker, producing a consistent lifecycle snapshot. A threaded regression verifies status blocks while the activation transaction lock is held. User-reported local validation: **30 tests + 11 subtests passed**, targeted compileall completed without errors and targeted Ruff returned **All checks passed!** Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`, regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`. See Validation Log. `RuntimeActivationController` serializes status, activation, rollback and recovery. Status acquires the controller lock and the manager transaction lock while reading the registry inventory, active identity, rollback snapshot availability and recovery marker. This makes the public status response a consistent lifecycle snapshot rather than a mixture of pre-/post-commit state. A focused threaded regression verifies that status blocks while the activation transaction lock is held. Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`. Local pytest/compileall/Ruff validation is pending; see Validation Log.

## Scope

Batch 06 owns the transition from a verified inactive ManagedRuntimeRegistry dependency closure to an active runtime pointer:

1. Validate that the exact installed records and package paths still match the registry.
2. Run a bounded, release-owned runtime health check for every package entrypoint.
3. Probe the runtime's actual capabilities and require every capability declared for that runtime.
4. Persist a last-known-good active-pointer snapshot before activation.
5. Atomically replace `active-runtime.json` only after all package probes succeed.
6. Synchronize active flags in the managed registry; the pointer is the activation commit point.
7. Restore the previous pointer and registry state on explicit rollback or failed post-commit reconciliation.
8. Recover pointer/registry consistency after process interruption through an explicit recovery call.

## Implementation

- `backend/agent/inference/runtime_activation.py`: `RuntimeActivationManager`, `RuntimeActivationError`, typed health/capability probe callbacks.
- `backend/agent/inference/runtime_activation_controller.py`: `InstalledRuntimeClosureResolver` maps a currently trusted exact catalog candidate to the unique installed records matching package digest, target, manifest sequence/digest, candidate fingerprint and entrypoint; `RuntimeActivationController` composes that resolver with the manager and bounded lifecycle API response.
- `backend/tests/test_runtime_activation_controller.py`: dependency-first closure mapping, installed-record drift rejection, exact root identity, status, rollback boundary and recovery-status regressions.
- `backend/tests/test_runtime_activation.py`: activation, capability mismatch, failed health check, rollback, unhealthy-pointer recovery and corrupt-pointer recovery regressions.
- `backend/api/runtime_activation.py`: authenticated status, exact-identity activation and explicit rollback endpoints. The client cannot submit paths, executable arguments, capability requirements or probes; responses expose only bounded runtime identities.
- `backend/main.py`: conditionally invokes the injected release-owned controller's recovery before serving requests. Recovery failure blocks activation lifecycle API operations.
- `desktop/lib/services/native_inference_service.dart` and `desktop/lib/screens/native_inference_screen.dart`: authenticated status/activate/rollback calls, installed-runtime inventory and explicit confirmation controls. Controls remain hidden when no release-owned controller is configured.
- `backend/tests/test_runtime_activation_api.py` and Desktop service regressions cover fail-closed behavior and response validation.
- `backend/agent/inference/__init__.py`: public exports.

## Identity and path invariants

- Activation receives the complete dependency closure as `RuntimeRecord` values already present in `ManagedRuntimeRegistry`; it does not accept URLs, archive paths or executable paths from a client.
- Each package directory and entrypoint is resolved beneath the configured managed runtime root. Symlinks, missing files, path escapes and non-executable entrypoints fail closed.
- The closure order is dependency-first and the root runtime is the final record, consistent with `resolve_required_dependency_closure`.
- Every package is probed before the active pointer changes. The composition resolver obtains required capability IDs from the trusted candidate's signed package metadata; it does not accept capability policy from Desktop. Unknown/missing capabilities fail closed.
- Every package in the trusted dependency closure must map to exactly one installed registry record with matching package SHA-256, target, manifest sequence/digest, candidate fingerprint and entrypoint. Missing, duplicate or drifted records reject activation.
- Health and capability probes are injected so platform/runtime-specific command lines and evidence are not guessed by this generic lifecycle manager. Production composition must provide bounded, non-shell probes and a reviewed capability-ID mapping.

## Active pointer and last-known-good state

- Canonical active pointer remains `runtimes/active-runtime.json`, schema version 1, compatible with the existing inference-time RuntimeRegistry resolver.
- Before pointer replacement, the manager atomically writes `runtimes/active-runtime.previous.json` with the complete previous pointer document (or `null` when no prior activation exists).
- Both files are private, same-directory atomic JSON writes with file and directory fsync on POSIX. Deactivation also fsyncs the runtime directory after removing `active-runtime.json`, so the absence of the pointer is persisted before recovery reports a terminal deactivated state. A directory-fsync failure is surfaced as `runtime_activation_state_write_failed`; recovery then reconciles registry flags to inactive and fails closed.
- If the active-pointer atomic replace succeeds but its following directory fsync fails, activation treats the result as an ambiguous commit: it attempts to restore the pre-activation pointer and reconcile registry flags to that pointer before returning the original write error. If that restoration/reconciliation also fails, it best-effort clears registry active flags and raises `runtime_activation_commit_recovery_failed`; startup recovery remains the final reconciliation authority.
- Pointer replacement is the activation commit point. Registry active flags are reconciled immediately afterward. A registry-sync failure restores the previous pointer and attempts to restore registry flags.
- Installed version directories are immutable and are never deleted by activation, rollback or recovery.

## Rollback and recovery

- Explicit rollback validates the saved pointer against the installed registry and reruns health/capability probes before restoring it.
- Explicit `recover()` validates the current pointer and installed closure. A healthy pointer is retained and registry flags are reconciled.
- If the pointer is malformed, missing its registry identity, or its package fails health/capability validation, recovery validates and restores the last-known-good snapshot. If no usable snapshot exists, it removes the active pointer and deactivates registry records rather than selecting an arbitrary version.
- Recovery does not download, install, provision trust/replay state, delete packages, or run implicitly during startup. The application composition layer must call it only after the managed roots and reviewed probes are available.
- Registry and activation lifecycle transactions are serialized across cooperating Backend processes by the shared application-state-root advisory lock. Direct external writers that bypass this lock remain outside the guarantee.

## Failure semantics

Stable errors include `runtime_health_check_failed`, `runtime_capability_probe_failed`, `runtime_capability_mismatch`, `runtime_active_pointer_invalid`, `runtime_active_pointer_registry_mismatch`, `runtime_activation_state_write_failed`, `runtime_activation_commit_recovery_failed`, `runtime_registry_activation_sync_failed`, and `runtime_rollback_snapshot_invalid`.

Any failure before pointer replacement leaves the active pointer unchanged. Recovery/rollback never removes installed package directories.

## Explicit integration boundaries

- This domain slice does not enable acquisition when release-owned trust configuration or the canonical replay checkpoint is absent.
- The generic manager does not invent a llama.cpp CLI capability mapping, platform-specific probe arguments, or timeout policy. Production composition must supply these reviewed callbacks.
- The reusable controller, exact installed-closure mapper and trusted-candidate provider adapter are implemented. `configure_release_runtime_activation()` exposes an opt-in pre-lifespan release composition hook; ordinary startup still leaves `app.state.runtime_activation_controller` unset. Release-owned bounded non-shell health/capability probes are still mandatory; no default CLI command, capability mapping or timeout is guessed.
- No inference-routing switch or real model inference smoke test is included. Packaged runtime acceptance and Batch 05 trust/replay provisioning remain separate release gates.
- Runtime/model loading and Provider Router enablement remain gated on successful runtime and model readiness.

## Release composition validation — 2026-11-21

**Focused local validation: PASS (user-reported).** From `backend/`:
- `.venv/bin/pytest -q tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation_api.py` — **56 passed, 11 subtests passed in 0.79s**.
- Targeted `compileall` over composition, provider, controller, manager, registry, API, tests and `main.py` — completed without reported errors.
- Targeted Ruff over the same implementation/test scope — **All checks passed!**

This validates the explicit composition slice only. It does not establish that release-specific probe callbacks are implemented, that the controller is configured in a packaged release, or that managed activation is integrated with real inference routing.

## Validation

**Controller composition validation: PARTIAL PASS (user-reported).** Focused pytest passed (29 tests + 11 subtests) and targeted compileall completed without errors. Ruff reported one `I001` import-order issue, fixed in commit `d0eb00d3050f5eb58fbc40500dc7c434851802d0`; rerun is pending. See `docs/history/VALIDATION_LOG.md`.

**Focused local automated validation: PASS (user-reported, 2026-11-21).** After syncing through `28f11af4d8cd0ec9a785e93181f2d7139f03df48` and running from `backend/`:

- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_manifest_v2_update.py tests/test_runtime_registry.py` — 35 passed, 11 subtests passed.
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_registry.py tests/test_runtime_activation.py` — completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_registry.py agent/inference/__init__.py tests/test_runtime_activation.py` — `All checks passed!`.

This is focused local automated validation only. Production probe composition, API/Desktop activation wiring, startup recovery invocation, packaged platform validation and real inference smoke tests remain open; see `docs/history/VALIDATION_LOG.md`.

## Authenticated API and Desktop boundary

The authenticated read-only inventory endpoint is independent of activation composition:

- `GET /api/v1/native-inference/runtime-activation/inventory` reads the durable `ManagedRuntimeRegistry` under the configured Application State Root and returns only `runtime_id` / `version` identities. It does not require a release-owned trusted-candidate lookup, health/capability probes, activation controller or successful activation recovery. Missing storage is represented as an empty inventory; unsafe or unreadable registry state fails closed with HTTP 503.
- Desktop uses this endpoint as the sole source for the **Installed** label, including after process restart. The activation `/status` endpoint remains a separate, stricter lifecycle snapshot and continues to fail closed when release activation composition/recovery is unavailable. An inventory read failure must never be interpreted as an empty inventory or as "not installed". Desktop renders an explicit unavailable state and disables Install until a successful inventory read.

The activation lifecycle endpoints require the existing local Desktop client authentication:

- `GET /api/v1/native-inference/runtime-activation/inventory` returns the durable installed Runtime identities and each record's persisted `active` boolean; it does not require the generic activation controller.
- `GET /api/v1/native-inference/runtime-activation/status` returns `active_runtime` (nullable identity), a bounded `installed_runtimes` list (runtime ID/version only), `rollback_available`, and `recovery_status`.
- `POST /api/v1/native-inference/runtime-activation/activate` accepts only `runtime_id` and `version`. The server-side controller resolves the installed dependency closure and owns all required capability/probe policy.
- `POST /api/v1/native-inference/runtime-activation/rollback` has no client-supplied policy or identity.

The API rejects unknown request fields, malformed controller results and responses containing additional/private fields. A missing controller returns an unavailable response. If startup recovery fails, all lifecycle endpoints remain unavailable. Desktop only displays activation controls after a valid status response; it requires explicit confirmation for activation and rollback.

The controller interface is a release-composition boundary, not a default implementation. It must provide synchronous `status()`, `activate(runtime_id, version)`, `rollback()` and `recover()` methods. These methods must use the current registry and the reviewed release-owned probes; they must not accept filesystem or executable policy from HTTP input.

---

## Integration validation status

The activation API, startup recovery hook, Desktop client and conditional activation/rollback controls are committed. **Focused local validation PASS:** user-reported Backend activation/API/registry/update tests (44 passed, 11 subtests), compileall, Ruff, Desktop service tests (89 passed), and scoped analyzer (39 info-level lints, no warnings/errors). This source integration does not claim that a release-owned controller is configured or that a real runtime can be activated.

### Trusted candidate lookup bridge — focused validation

The activation controller's candidate lookup boundary now has a provider adapter that resolves an exact runtime ID/version from the same current trust-verified catalog path used by consent review. Missing release configuration/replay checkpoint and absent or incomplete exact candidates fail closed. User-reported focused validation: 41 tests and 11 subtests passed; targeted compileall completed without errors; targeted Ruff passed. The adapter remains an injection point: this change does not configure the controller, define runtime health/capability probes, or alter inference routing.

### Trusted candidate lookup bridge — focused validation

The activation controller's candidate lookup boundary now has a provider adapter that resolves an exact runtime ID/version from the current trust-verified catalog, reusing the consent provider's shared manifest-verification and catalog-resolution path. Missing release configuration/replay checkpoint and absent or incomplete exact candidates fail closed. User-reported focused validation: 41 tests and 11 subtests passed; targeted compileall completed without errors; targeted Ruff passed. The adapter remains an injection point: this change does not configure the controller, define runtime health/capability probes, or alter inference routing.

## Nested Runtime Probe package-directory symlink validation — 2026-11-22

The probe callback resolver now checks every path component from the canonical managed Runtime Root through both the registry's nested `package_directory` and the package-relative `entrypoint`, rejecting symlinked ancestors before executable matching. Developer-reported focused macOS validation: `tests/test_runtime_probe_callbacks.py` — 14 passed, 2 subtests passed; targeted compileall completed without reported errors; targeted Ruff passed. This does not remove concurrent path-replacement race or external-writer concerns and does not satisfy Windows-native, release-owned probe/trust, packaged Runtime or real inference gates. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.


## Batch 06 — RuntimeProbePolicy signed environment constraints (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

RuntimeProbePolicy independently enforces the environment allowlist defined by the signed Runtime Manifest Contract: HOME, LANG, LC_ALL, PATH and TMPDIR. It also enforces RuntimeProbeRunner per-value and aggregate byte limits, rejects NUL, and requires strict UTF-8 encodability. This keeps the typed policy boundary fail-closed even when constructed outside TrustedRuntimeProbePolicyResolver; the runner validates the environment again immediately before process creation.

Regressions cover unsupported keys, NUL and invalid UTF-8 values, oversized individual values and aggregate overflow. Source commits: 62fa5aa1f6364773677489ad81a226ab191f435c and b4b9f10c25fbb56ee6cc677924f22ec9cd879aee; tests: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb and e1f3153faa1253f9efea80f0143d53f4dcd262ed. Local validation is pending. See docs/history/VALIDATION_LOG.md.


## Batch 06 — RuntimeProbePolicy argument-vector validation (2026-11-22)

The typed RuntimeProbePolicy trust boundary independently validates directly constructed health/capability argument vectors: runner-aligned maximum argument count, non-empty arguments, NUL rejection, strict UTF-8 encodability, per-argument byte ceiling and aggregate byte ceiling. RuntimeProbeRunner repeats final validation immediately before process execution. Developer-reported focused macOS validation: 18 tests and 11 subtests passed; targeted compileall completed without reported errors; targeted Ruff passed. This does not configure release-owned probe policy or prove packaged Runtime/real inference acceptance. Windows-native and other Batch 06 gates remain open; see `docs/history/VALIDATION_LOG.md`.

## Batch 06 — RuntimeProbePolicy timeout normalization and finite-value validation (2026-11-22)

The typed `RuntimeProbePolicy` boundary now converts timeout values to a finite float within the RuntimeProbeRunner's supported minimum/maximum range. Conversion overflow/value errors are normalized to `RuntimeProbePolicyError`; NaN and positive/negative infinity are rejected. This prevents direct construction from bypassing the signed-manifest parser's finite/range guarantees.

Regression coverage includes NaN, positive infinity, negative infinity and an integer too large to convert to float. Source: `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`; test: `dd4bb2ca8396379441247daabe9da8a7d2381930`. Developer-reported focused macOS validation: 19 passed, 15 subtests passed; targeted compileall and Ruff passed. This is module-level evidence only; Windows-native, release-owned trust/probe, packaged Runtime and real inference gates remain open.
