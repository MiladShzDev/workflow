## Batch 06 — Runtime Probe runner timeout boundary

`RuntimeProbeRunner.run()` validates timeout values at the execution boundary: values must be numeric, convertible to a finite float, and within the runner's supported minimum/maximum. Conversion overflow/value failures and NaN/infinity are normalized to `RuntimeProbeExecutionError("runtime_probe_timeout_invalid")`; the normalized value is used for platform dispatch and all execution/CPU timeout calculations. The policy object performs its own earlier validation, while the runner retains this independent final boundary check for direct callers.

Developer-reported focused macOS validation: `tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — 14 passed, 5 skipped, 4 subtests passed; targeted compileall and Ruff passed. The skipped tests are not Windows-native acceptance. Batch 06 remains OPEN; see `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — atomic Registry publication for activation closures (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Activation and pointer recovery now reconcile the complete selected dependency closure through one Managed Runtime Registry publication. The Registry validates exact immutable installed-record metadata and updates all affected active flags in one atomic replacement; it no longer performs a sequence of per-record writes for the activation closure. Recovery with no trusted pointer clears all active flags in one publication. The active pointer remains the durable activation commit point: if the process stops after pointer publication but before Registry publication, startup recovery derives the Registry state from that pointer.

This narrows the process-crash interval during Registry synchronization and reduces repeated file writes/fsyncs. It does not make the pointer and Registry a single cross-file atomic transaction, and does not establish power-loss guarantees beyond the existing file/directory durability mechanisms. Focused local validation is pending; see `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — abrupt process termination at activation commit boundary (FOCUSED LOCAL VALIDATION PASS — DEVELOPER-REPORTED)

A process-level regression suite exercises two persistent activation transaction boundaries with an actual child-process termination. First, the child exits after the previous-pointer backup is durably published but before the new active pointer is committed; a fresh manager must retain and reconcile the prior activation. Second, the child exits after the new active pointer is committed but before Registry synchronization; a fresh manager must retain the healthy committed pointer and reconcile Registry flags to it.

Developer-reported local macOS validation for `backend/tests/test_runtime_activation.py`: **22 passed in 0.30s**; targeted `compileall` completed successfully and Ruff returned **`All checks passed!`**. This covers that test module only, not the full Backend suite, power-loss behavior, packaged binaries or inference. Batch 06 remains open. Exact evidence: `docs/history/VALIDATION_LOG.md`.
## Batch 06 — durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

The managed-runtime registry now fsyncs its application-state root directory after POSIX atomic replacement. If that post-replace directory fsync fails, it compares the visible registry with the exact payload it published and attempts to restore the prior registry bytes atomically (or remove the file when no prior registry existed), then fsyncs the directory again. A failed or state-mismatched restoration raises `runtime_registry_commit_recovery_failed`.

The installer preserves newly published package directories and their ownership markers when it receives that ambiguous-recovery error. A later explicit install reconciles the marker against the registry state that survived. The Windows path is unchanged. Final installer exception classification is in commit `ab29cc14791c073617476d9deff8ee6ff9a9652b`. This does not establish universal power-loss durability, non-cooperating-writer safety, or durability of package-tree contents/renames. Developer-reported focused local macOS validation passed: **62 pytest tests + 11 subtests** across installer, registry and activation, with targeted compileall, Ruff and `git diff --check` also passing. This does not establish Windows durability, universal filesystem power-loss guarantees or arbitrary external-writer safety. Exact evidence: `docs/history/VALIDATION_LOG.md`; see ADR-102.

---

## Batch 06 — Runtime Probe CPU ceilings and platform-qualified memory limits (FOCUSED LOCAL VALIDATION PASS — macOS)

The bounded Runtime Probe runner enforces a hard per-process CPU-time budget before the installed entrypoint executes:

- CPU time: min(30 seconds, ceil(signed probe timeout)); at least one CPU second, while preserving a lower inherited limit.
- Windows memory: 512 MiB per process using JOB_OBJECT_LIMIT_PROCESS_MEMORY.
- Non-Darwin POSIX memory: 512 MiB per process using RLIMIT_AS (virtual address space).
- Darwin/macOS: RLIMIT_AS is not applied. Darwin aliases RLIMIT_AS to RLIMIT_RSS, and the reported local failure confirms that this is not a usable hard address-space cap for the Python bootstrap. macOS therefore has CPU-time, wall-clock, output, concurrency and process-group controls, but **no hard per-process memory cap in this slice**.
- Supported POSIX platforms use a trusted Python standard-library bootstrap to set limits before execve of the validated entrypoint. Windows configures its Job Object before resuming the suspended child.
- The limits are code-owned and do not change the signed manifest schema. POSIX virtual address-space and Windows committed-memory are different native accounting metrics.

These controls are per-process, not aggregate process-tree quotas or an OS sandbox. This slice does not change activation semantics or the ADR-066 inference trust boundary. macOS memory isolation remains an explicit platform gap and must not be represented as accepted.

Developer-reported macOS focused validation: **12 passed, 5 skipped in 2.56s** for `tests/test_runtime_probe_runner.py` and `tests/test_runtime_probe_windows.py`; targeted `compileall` completed without reported errors and targeted Ruff returned `All checks passed!`. The five skipped tests are not PASS evidence; Windows-native Job Object behavior still requires Windows-host execution. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---


## Batch 06 — interrupted installer publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

Each newly extracted package directory receives a private package-local ownership marker containing the canonical inactive RuntimeRecord identity before its staging directory is renamed to the immutable final path. On the next explicit install, recovery runs under the installer lifecycle lock followed by the shared runtime transaction lock, scans at most 8,192 direct-child entries, and accepts only regular, single-link marker files up to 4 KiB. An exact registry identity and immutable-field match (ignoring a subsequently changed active flag and installed_at metadata) preserves the package and clears the marker. If no registry identity or path reference exists, the marked directory is an interrupted pre-publication orphan and is removed. Conflicting registry references fail closed without deleting the directory. Unknown/malformed markers, symlinks and unmarked entries are preserved.

Marker cleanup after successful atomic registry publication is best-effort and can be completed by a later explicit install. This is process-crash reconciliation on the next explicit install, not a startup sweep or power-loss durability guarantee. It does not protect external writers. Developer-reported focused installer/registry/activation validation passed: **92 pytest tests + 15 subtests**, targeted compileall and Ruff; exact commands and source commits are in docs/history/VALIDATION_LOG.md. The separate staging ownership-claim interval is closed by the preclaimed staging recovery described below.

---

## Batch 06 — preclaimed abandoned runtime staging recovery (FOCUSED LOCAL VALIDATION PASS)

The Runtime Manifest v2 installer allocates a cryptographically unique staging name and creates/fsyncs its exclusive adjacent `.owner` sidecar before creating the staging directory. On the next explicit install, recovery inspects at most 8,192 direct children and removes only an exact marked staging directory or valid marker-only claim. Marker files must be regular, single-link and the exact expected size/content; unknown/unmarked entries, malformed markers, symlinks and unrelated data are preserved. Normal completion and handled failures remove the operation's owned staging directory and marker.

This is deliberately bounded process-crash recovery, not a general staging-root cleanup or power-loss guarantee. Final-directory/registry commit recovery is handled by the separate section above. No startup sweep, active-pointer change, release trust provisioning or inference-routing change is introduced. Developer-reported focused local validation for the preclaimed-staging revision passed: **96 pytest tests + 15 subtests**, targeted compileall and Ruff. Exact commands and source commits are recorded in docs/history/VALIDATION_LOG.md.

---
## Batch 06 — fail-closed runtime recovery snapshot handling (FOCUSED LOCAL VALIDATION PASS)

Recovery accepts a previous activation only when the backup JSON has exactly `schema_version` and `previous`, schema version is the integer `1`, the pointer resolves to the exact installed registry closure, and every package passes the release-owned health and capability probes. Invalid JSON, unknown schema, malformed pointer, registry drift or unhealthy previous packages makes the backup unavailable.

When no trustworthy previous activation exists, recovery removes the active pointer and deactivates registry active flags. If the pointer path cannot safely be replaced or removed (for example, it is a symlink), registry active flags are cleared before the filesystem error is propagated. This prevents registry state from continuing to advertise an activation that recovery could not durably publish.

Regression coverage includes corrupt backup JSON, unsupported backup schema, unhealthy previous package and symlinked active pointer. Focused local validation passed (user-reported, 2026-11-21): 37 pytest tests passed in 0.74s across activation/controller/composition/API; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. This validates the recovery-hardening slice only, not full Batch 06 or production acceptance. See `docs/history/VALIDATION_LOG.md`.

## Batch 06 — signed runtime probe policy integration (FOCUSED LOCAL VALIDATION PASS)

Runtime Manifest v2 package metadata now accepts an optional signed `probe_policy` object. It defines separate non-empty health and capability argument vectors, a timeout between 0.1 and 30 seconds, and an environment restricted to `HOME`, `LANG`, `LC_ALL`, `PATH`, and `TMPDIR`. Argument count and byte sizes, environment size, NUL bytes, unknown fields and timeout types are validated by the manifest contract parser. The policy is covered by the manifest signature and candidate fingerprint. For packages without a policy, the prior fingerprint canonicalization is preserved.

The consent provider resolves a policy only from a fresh trust-verified manifest and only when the installed record matches the manifest sequence/digest, candidate fingerprint, target, package digest, runtime/version and entrypoint. Dependency packages are matched against the exact dependency closure. TrustedRuntimeProbePolicyResolver does not cache converted policy objects: it consults the provider on every health/capability resolution. The provider alone owns the bounded cache of verified manifests and may reuse one only while it is unexpired and its sequence/digest match the installed record. This prevents derived policy data from outliving the trust freshness decision.

Release activation composition now constructs the bounded probe callbacks and obtains their policies through that trusted provider path. No probe command or environment can be supplied by Desktop or HTTP. Missing policy fails closed at activation; package installation/review remains possible. No llama.cpp flags or capability meanings are invented.

This connects the policy boundary but does not provision concrete production policy values. The bounded runner now has a POSIX process-group path and a Windows Job Object path; the Windows implementation is source-committed but its local validation is pending, with native integration requiring a Windows host. Packaged trust/replay configuration and real inference routing remain open. Developer-reported focused local validation on 2026-11-21: pytest **104 passed, 38 subtests passed in 5.46s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** after the final UP037 annotation correction (`5b3be23a455bd6651cf4bc5b90ebadb98055aed0`). The fixture timeout was increased to 10 seconds before the successful pytest rerun. This is a focused slice, not full Batch 06 or production acceptance. See ADR-100 and `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — bounded runtime probe execution primitive (FOCUSED LOCAL VALIDATION PASS)

A reusable cross-platform process runner provides shell-free, package-contained command execution with explicit environment allowlisting, bounded argv/environment, a 30-second maximum timeout, 64 KiB stdout/stderr limits enforced while streaming, and concurrency capped at two. POSIX terminates the process group on timeout or output overflow. Windows creates the child suspended, assigns it to a kill-on-close Job Object before resuming execution, restricts inherited handles to explicit standard streams, and drains output through bounded reader threads. When the primary Windows probe exits, remaining Job Object descendants are terminated so inherited pipe handles cannot keep readers alive. Nonzero exit status remains evidence, not success.

The Windows path fails closed if Job Object creation/assignment, process resume, output supervision or cleanup fails. This is process-tree supervision only: it does not provide an OS sandbox or CPU/memory quotas. No llama.cpp command line, capability parser, or default activation callback is assumed. The primitive is not yet connected to production release composition. Packaged release trust, resource isolation and actual inference routing remain open. The original POSIX runner slice was locally validated; the Windows supervisor and cross-platform dispatch are source-committed with local validation PENDING. Windows-native integration tests execute only on Windows. Exact commands and source commits: `docs/history/VALIDATION_LOG.md`. This is not full Batch 06 acceptance.

## Batch 06 validation update — installer/activation lock domains (2026-11-21)

The focused local validation for installer lifecycle serialization and shared activation/registry publication locking passed: **73 tests, 11 subtests**, targeted compileall, and targeted Ruff (All checks passed!). This validates only the lock/installer integration slice. Concrete release-owned health/capability probes, bounded process isolation, packaged acceptance, and production inference routing remain separate open gates. See docs/history/VALIDATION_LOG.md.

### Batch 06 — installer publication serialization (FOCUSED LOCAL VALIDATION PASS)

The install-only Runtime Manifest v2 installer now uses a dedicated `.managed-runtime-install.lock` to serialize cooperating installer lifecycles over shared resumable artifact paths and staging; recursive same-thread installation is rejected. During final immutable package-directory publication and the atomic inactive-registry update, it additionally acquires `.managed-runtime.lock`, shared with registry mutations and activation/rollback/recovery. Download and extraction do not hold the activation transaction lock, so an in-progress network transfer does not block activation/status. Lock ordering is install lock then transaction lock; the transaction lock remains held through cleanup after a failed publication. User-supplied progress/checkpoint callbacks are kept outside the transaction lock. These are advisory locks for cooperating MYAGENT processes only; external writers remain outside the guarantee. Ownership-marked abandoned extraction staging is recovered by the bounded slice above; the marker-creation and final-directory/registry commit crash windows remain open.

Source commits and focused validation commands: `docs/history/VALIDATION_LOG.md`. Local pytest, compileall and Ruff validation are pending.

### Batch 06 — cross-process activation transaction lock (FOCUSED LOCAL VALIDATION PASS)

Managed runtime registry mutations and activation lifecycle transactions now share an application-state-root advisory file lock. This prevents cooperating Backend processes from racing registry read-modify-write operations against active-pointer publication, rollback or recovery. The lock is reentrant within a thread; read-only registry construction/listing does not create its lock file. Symlinked, non-regular and multiply-linked lock files fail closed. The lock is advisory and does not constrain external writers that do not use MYAGENT's registry implementation.

Source commits: `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`, `1a09933f02abf293ddda79a7e88d9ecafa2d352b`, `b3be69ffc521a1b514ceb1fc4fa1625b8b24f345`, `06bc132d2283f339a26857476d8c62da3d8b880e`, `93439eeef42a959e8448d780d5ff14c035175e34`, `d72f83d37a89b2fae66e6f811f87161de4372daf`, `7d6b4468c702adeafa4f32104e12183154b0596f`, `df8830070a2e83cd3bad349214dc933cb85f870a`, tests `1f3f62659edf203377caf44b399d5a37132a98d8` and `73be612604a73d4bacfd300a1fdde533706f616a`. Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** Full Batch 06 and packaged acceptance remain open.

## Batch 06 — bounded capability evidence validation (FOCUSED LOCAL VALIDATION PASS)

Activation rejects capability probe outputs and signed required-capability inputs exceeding the v2 manifest maximum of 64 identifiers, malformed identifiers outside the manifest grammar, and duplicate required IDs. These checks run before active-pointer publication. This is a bounded data-contract guard, not a concrete OS/runtime probe or a claim of timeout/process isolation.

Source commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`. User-reported focused validation: **60 passed, 11 subtests passed**, compileall completed without errors and Ruff **All checks passed!**


Activation rejects capability probe outputs and signed required-capability inputs exceeding the v2 manifest maximum of 64 identifiers, malformed identifiers outside the manifest grammar, and duplicate required IDs. These checks run before active-pointer publication. This is a bounded data-contract guard, not a concrete OS/runtime probe or a claim of timeout/process isolation.

Source commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`. Local validation is pending.


### Batch 06 — explicit release activation composition (FOCUSED LOCAL VALIDATION PASS)

- Added a release composition builder and main.py hook that connect the consent provider's exact trusted-candidate lookup to the installed-closure resolver and transactional activation manager.
- Composition uses the same ManagedRuntimeRegistry instance for resolver and manager, and requires the provider's validated app-state storage plus existing replay checkpoint. It does not fetch a manifest or provision replay state during startup composition.
- Release bootstrap must supply the exact host PlatformTarget and bounded non-shell health/capability callbacks before lifespan startup. Missing callbacks/configuration, unsafe storage, late configuration or controller replacement fail closed.
- Ordinary Backend startup remains activation-disabled. No default CLI flags/probes or accelerator capability mappings are invented; ADR-066 app-bundle inference routing remains separate.
- User-reported focused validation: **56 tests + 11 subtests passed in 0.79s**, targeted compileall completed without errors, and targeted Ruff returned **All checks passed!** Exact commands and source commits: docs/history/VALIDATION_LOG.md.

### Batch 06 — trusted candidate lookup bridge (FOCUSED LOCAL VALIDATION PASS)

- Added an activation-facing exact candidate lookup method to `RuntimeConsentCandidateProvider`; it reuses the current signed-manifest, trust-store, replay-checkpoint, host-target and catalog resolver path used for consent review.
- Lookup is exact by runtime ID/version and rejects incomplete review metadata. Missing release configuration, absent/corrupt replay checkpoint, manifest verification errors and missing candidates fail closed.
- Replay state is never provisioned by the adapter. Startup remains network-free and the controller remains unset by default; `configure_release_runtime_activation()` now provides an explicit pre-lifespan release hook. Reviewed non-shell health/capability probes remain a separate release gate.
- User-reported focused validation: 41 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!` after Ruff correction commit `94b71f6d467f47605714cba8261576949adb6946`.
- Source commits: `6ca496acbac1372afe73b11d0a28d58e56709c5f`, Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`, import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`, `aeecc99ac672b871b0bc94ed966ea357a1d27140`.
- Focused local validation passed; exact commands and evidence are in `docs/history/VALIDATION_LOG.md`.

---

### Batch 06 routing-boundary test follow-up — 2026-11-21

The bootstrap precedence regression fixture was corrected to provide a valid newline-terminated managed active pointer and executable, and the test imports were reordered. `RuntimeRegistry.SUPPORTED_PLATFORMS` now uses a `ClassVar[set[str]]` annotation. Initial user-reported run before these fixes: 8 pytest passes and compileall success; Ruff reported RUF012/I001, both fixed in commits `163b44c2da68729684b0cc3d0fd254fa73859fda` and `499b6389e5b16c82b3ddf3ea389766da8f19485a`. Post-fix user-reported validation passed: 8 bootstrap tests, targeted compileall and targeted Ruff (`All checks passed!`); see `docs/history/VALIDATION_LOG.md`.

### Batch 06 routing isolation amendment — 2026-11-21 (SOURCE COMMITTED; VALIDATION PENDING)

Managed-runtime activation state and Native Inference readiness are distinct. In the Desktop-launched macOS application, the app-bundle runtime composition is authoritative: `MYAGENT_APP_BUNDLE_PATH` selects the verified bundled llama.cpp executable and prevents explicit executable or managed-root overrides from changing the selected engine. This preserves ADR-066 and prevents the managed `active-runtime.json` pointer from bypassing signed-bundle verification. The unbundled development composition may resolve the managed active pointer, but that does not constitute packaged acceptance. A focused bootstrap regression covers the bundle-precedence rule. Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`; focused local pytest (8 passed), compileall and Ruff passed.
## Batch 06 controller lifecycle serialization — FOCUSED LOCAL VALIDATION PASS

- Controller status, activation, rollback and recovery are serialized. Status reads installed inventory, active runtime, rollback availability and recovery marker under the manager's activation transaction lock, preventing a mixed lifecycle snapshot during pointer/registry reconciliation.
- A threaded regression verifies status waits until an activation transaction releases the lock.
- User-reported focused validation: **30 tests + 11 subtests passed**, targeted compileall completed without errors, targeted Ruff **PASS**.
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`, regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`. Full release composition, trusted candidate lookup and runtime probes remain open.

- Controller status, activation, rollback and recovery are serialized. Status reads the installed inventory, active runtime, rollback availability and recovery marker under the manager's activation transaction lock, preventing a mixed lifecycle snapshot during pointer/registry reconciliation.
- A threaded regression verifies status waits until an activation transaction releases the lock.
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused local tests, compileall and Ruff are pending. This hardening does not supply release-owned trust, candidate lookup or runtime probes.

## Batch 06 implementation boundary — Runtime Activation, Health Check, Rollback & Recovery (CORE VALIDATED; API/DESKTOP INTEGRATION SOURCE COMMITTED; RELEASE COMPOSITION OPEN)

- Added `backend/agent/inference/runtime_activation.py` with `RuntimeActivationManager`, operating only on complete installed `RuntimeRecord` dependency closures.
- Activation revalidates registry identity and contained package/entrypoint paths, runs health and capability probes for each package, persists the prior pointer, then atomically replaces `active-runtime.json`.
- The previous pointer is retained in `active-runtime.previous.json`; explicit rollback validates it before restoration. Explicit recovery reconciles pointer/registry state and rolls back an unhealthy, corrupt or registry-mismatched current pointer. With no usable backup, it deactivates rather than selecting an arbitrary version.
- Registry active flags are synchronized after pointer commit; immutable package directories are never deleted by activation/rollback/recovery.
- User-reported focused local validation after syncing through `28f11af4d8cd0ec9a785e93181f2d7139f03df48`: targeted pytest **35 passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Exact commands and corrective commits are recorded in `docs/history/VALIDATION_LOG.md`.
- Health/capability probe callbacks and required capability policy remain release-owned. The generic manager intentionally does not guess executable flags or platform semantics.
- Added authenticated `GET /api/v1/native-inference/runtime-activation/status`, `POST .../activate` and `POST .../rollback`. Requests contain only exact runtime ID/version; server-side controller owns installed-closure resolution and probe policy. API response validation prevents private path leakage.
- Added `runtime_activation_controller.py`: a trusted-candidate-to-installed-record resolver enforces exact dependency-first closure identity across target, package digest, manifest sequence/digest, candidate fingerprint and entrypoint. The controller composes this resolver with the transactional manager and exposes only the bounded status/activate/rollback shapes already enforced by the API.
- The controller derives required capabilities from the trusted candidate's signed package metadata; its candidate lookup and bounded non-shell health/capability probes remain release-owned injection points. The composition layer does not trust a `RuntimeCatalogCandidate` from an untrusted source.
- `main.py` invokes recovery before serving requests only when a release-owned controller has been injected. A failed recovery blocks lifecycle API calls; no controller is configured by default.
- Desktop now has authenticated activation status/activate/rollback clients and confirmation controls over the installed-runtime inventory. The controls remain hidden while the release controller is unavailable.
- **Previously validated integration scope (user-reported):** Backend 44 tests + 11 subtests, compileall and Ruff; Desktop 89 service tests and scoped analyzer with 39 info-only lints and no warnings/errors. New controller slice: 29 tests + 11 subtests, targeted compileall and targeted Ruff PASS (user-reported; Ruff output: `All checks passed!`). The import-order correction is committed in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. No release-owned candidate lookup/probe implementation, packaged runtime acceptance or real model smoke test is claimed. Production acquisition remains fail-closed on the Batch 05 trust/replay release gates.
- Normative details: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; decision: ADR-097.

---

## Batch 05 implementation boundary — Runtime Downloader & Secure Installer (FOCUSED LOCAL AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- `runtime_v2_downloader.py` provides resumable allowlisted HTTPS Range downloads with candidate-bound partial metadata, strict Content-Range and size accounting, SHA-256 verification and atomic artifact publication.
- `runtime_manifest_v2_installer.py` re-resolves the exact trusted candidate, installs required dependencies dependency-first, independently verifies artifacts, securely extracts bounded ZIP/TAR.GZ archives, validates entrypoint presence without execution, and publishes immutable version directories with one atomic inactive registry update.
- `ManagedRuntimeRegistry.register_many` publishes the complete dependency closure atomically. Failed staging/registry commits clean only installer-owned paths; unowned data and active runtime state remain untouched.
- The authenticated Approve decision path re-fetches and verifies signed manifest/replay/candidate state, consumes the exact one-time approval, then installs. Decline/Defer do not download or install.
- Desktop strictly validates the install response and reports installed-but-inactive state.
- **User-reported local validation:** Backend targeted tests **52/52 PASS**, targeted Ruff **All checks passed!**, and `.venv/bin/python -m compileall -q agent api tests main.py` completed without errors. Desktop focused tests **85/85 PASS** (Composer controls 1/1 and Native Inference service 84/84). `flutter analyze --no-fatal-infos` completed with **0 errors, 0 warnings and 96 info-level lints**. Formatter verification was not run and is not claimed.
- **Validated scope:** focused local automated implementation and regression coverage. Packaged acquisition remains unaccepted until release-owned trust configuration and the existing replay checkpoint are provisioned and exercised.
- No active pointer, active registry flag, executable launch, health-check, model load or inference activation is introduced. These are Batch 06 responsibilities.
- Normative details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; API amendment: `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; next: Batch 06 — Activation, Health Check & Rollback.

---

## Batch 03 implementation boundary (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Implemented source:
- `backend/agent/inference/runtime_catalog.py`: `TrustedRuntimeCatalogResolver`, immutable candidate/resolution/rejection records and canonical candidate fingerprint schema v1.
- `backend/tests/test_runtime_catalog.py`: focused target, capability, dependency, version pinning, fingerprint, provenance and trust-boundary regressions.
- `backend/agent/inference/__init__.py`: public domain exports.
- Normative details: `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`; decision: ADR-094.

The resolver accepts only `TrustedRuntimeManifestV2`, applies exact OS/architecture/backend/ABI, app-version and capability filtering, then resolves each exact root version's required dependencies in dependency-first order. Every package in a closure must independently satisfy the app-version and capability policy. Candidate identity binds signed manifest sequence/digest and every package's archive, entrypoint, resource, dependency, capability, license and provenance metadata. Incomplete review metadata remains visible but is not review-ready. Invalid dependency closure produces a stable rejection and never a partial candidate.

This is a read-only domain resolver. It does not fetch or verify trust itself, provision replay state, expose an API/UI, request consent, download, install, activate, health-check or execute runtimes. Existing acquisition gates remain fail-closed. User-reported local validation: 44/44 focused tests passed; targeted compileall completed with exit 0 and no output; targeted Ruff reported `All checks passed!`. Evidence and exact commands: `docs/history/VALIDATION_LOG.md` (2026-11-21).

---

## Batch 04 implementation boundary — User Consent & Approval Workflow (CLOSED — FOCUSED VALIDATION PASS; ANALYZER DEBT RECORDED)

Implemented source:
- `backend/agent/inference/runtime_consent_workflow.py`: immutable review identity, candidate-bound decision records, private atomic decision journal, bounded expiry and one-time approval consumption.
- `backend/agent/inference/runtime_consent_provider.py`: lazy v2 candidate provider. Every review and decision re-fetches the release manifest, verifies signature/freshness/replay, resolves exact target/dependency closure and compares the complete candidate fingerprint. It never provisions trust or replay state.
- `backend/api/runtime_consent.py`: authenticated review and decision endpoints; short-lived server-owned review sessions are bounded and single-use.
- `desktop/lib/services/native_inference_service.dart` and `desktop/lib/screens/native_inference_screen.dart`: explicit candidate review, provenance/dependency display, Approve/Decline/Defer actions, pending-state protection and a separate confirmation dialog for updates.
- Focused tests: `backend/tests/test_runtime_consent_workflow.py`, `backend/tests/test_runtime_consent_provider.py`, `backend/tests/test_runtime_consent_api.py`, and Desktop service tests.

API:
- `POST /api/v1/native-inference/runtime-consent/review`
- `POST /api/v1/native-inference/runtime-consent/decisions`
Both require authenticated local Desktop access. Decision requests carry only a server-issued review ID, action and strict update-approval boolean; package URLs/digests/paths are never accepted from the client.

Decision semantics:
- Approve, Decline and Defer are candidate-bound to manifest sequence/digest, candidate fingerprint, runtime ID/version and full target tuple.
- Review sessions and decisions expire after 15 minutes. Approvals can be consumed once for the exact identity; they are not blanket or startup authorization. Batch 05 must independently re-fetch/re-verify the manifest and re-resolve the candidate immediately before consumption/download; the consent journal alone is never sufficient.
- The decision endpoint re-resolves the candidate against a newly fetched and verified manifest. Missing, changed or incomplete candidates return `review_required` without persisting approval.
- Updating an active installed version requires a separate confirmation dialog and `explicit_update_approval=true`; the decision record also binds the exact previously installed version, and later one-time consumption must match that baseline.
- Consent persistence creates only the private `runtime-security/runtime-consent-decisions.json` journal beneath an already-existing app-state root. It does not create a runtime install/staging root.

Safety boundary and release blocker:
- Approval is recorded only. No downloader, installer, activation, health check or updater is called; all response flags explicitly report no download/install/activation.
- The packaged `MYAGENT_RUNTIME_ACQUISITION_CONFIG` resource is still `{}`, `MYAGENT_APP_VERSION` is supplied only from the signed Desktop bundle's `CFBundleShortVersionString`, and replay-state provisioning remains a separate release-controlled operation. Consequently the production candidate provider fails closed and the UI reports candidate review unavailable until reviewed trust configuration and an existing replay checkpoint are supplied.
- The prior `/runtime-catalog/check` route is not registered in the current Backend router source; Batch 04 introduces the authenticated UMRMP v2 review/consent API rather than reviving retired legacy catalog/install routes.
- Local focused validation: Backend 142/142 tests PASS, targeted compileall PASS and Ruff PASS after the import-order correction; Desktop service tests 83/83 PASS, Dart formatter verification 0 changed files, and macOS Runner XCTest 10/10 PASS. The scoped Flutter analyzer exited 1 with 2 `unused_field` warnings and 49 info-level lints; this known issue is explicitly accepted as follow-up analyzer debt, not reported as analyzer PASS.
- Batch 04 is CLOSED for its candidate-consent workflow scope. Packaged candidate discovery remains fail-closed until release-owned trust configuration and an existing replay checkpoint are provisioned. Download/install/activation/health-check/rollback and Native Inference / Phase 25.7 acceptance remain outside this batch and OPEN.

Normative API details: `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; decision: ADR-095.

### Batch 06 — trusted activation candidate lookup validation

The consent provider now exposes exact current trusted-catalog candidate resolution for the activation-controller boundary, sharing manifest verification and catalog resolution with consent review. It requires release-owned configuration and the existing replay checkpoint, and fails closed if either is unavailable. Focused user-reported local validation: 41 tests, 11 subtests, compileall and Ruff passed. Production release composition, bounded non-shell health/capability probes, packaged acceptance and inference integration remain open.


## 2026-11-22 — Batch 06 release startup composition integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Status:** SOURCE COMMITTED; local pytest/compileall/Ruff validation pending. No signed release configuration, trust anchor, replay checkpoint, actual Runtime artifact, Windows host or packaged inference result is fabricated or claimed. Batch 06 remains OPEN pending those external acceptance gates.

---



## Batch 06 — release startup composition integration (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

Backend lifespan now attempts the release-owned Runtime activation composition before startup recovery when no controller has already been injected. The bridge resolves only the exact local PlatformTarget through the existing consent candidate provider and still requires the pre-existing validated app-state root, trusted acquisition configuration and replay checkpoint. It does not provision trust/replay state, fetch manifests, or infer probe arguments. Expected composition failures leave activation unavailable and fail-closed while unrelated Backend startup can continue. A release launcher may still inject a controller before lifespan.

The startup boundary catches only the expected input/configuration error classes; unexpected programming/system exceptions are not silently swallowed by a broad `except Exception`. Developer-reported focused macOS validation: **92 passed, 22 subtests passed in 3.57s** across Runtime Activation, probe callbacks, consent provider and Backend lifespan tests; targeted compileall completed without reported errors and Ruff returned `All checks passed!`. Correction commits: `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a`, `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7`. This is not production release acceptance. Signed trust/probe inputs, existing replay checkpoint provisioning, real Runtime artifacts, Windows-native validation, packaged restart/recovery and actual inference remain external acceptance gates. Batch 06 remains OPEN.

## Batch 06 — Windows aggregate Job Object memory limit (SOURCE IMPLEMENTED; WINDOWS VALIDATION PENDING)

Windows managed probes now receive both a 512 MiB per-process memory ceiling (`JOB_OBJECT_LIMIT_PROCESS_MEMORY`) and a 512 MiB aggregate committed-memory ceiling for the complete supervised Job Object (`JOB_OBJECT_LIMIT_JOB_MEMORY`). Both are configured before the suspended primary process is resumed, so descendants inherit the same Job Object accounting boundary. The values remain code-owned and are not caller-configurable.

This is an aggregate memory ceiling for the Windows Job Object only. It does not provide aggregate CPU/disk/network quotas or a complete OS sandbox. Windows-host execution and resource-exhaustion acceptance remain required. Darwin hard memory isolation remains unsupported under ADR-104; ADR-066 inference readiness remains separate.

## 2026-11-22 — Batch 07/08 Runtime Acquisition Operations & Model Compatibility Handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

### Implemented source slice

1. **Operation API:** candidate-bound approve now starts a RuntimeInstallOperationManager operation and returns HTTP 202 plus operation_id. The manager stores state in SQLite, enforces one active install, exposes latest/by-ID status and cancellation, and marks non-terminal records interrupted after Backend restart rather than replaying side effects.
2. **Installer progress:** provider callbacks reach the v2 installer. Progress stages include validating, downloading, staging, installing, and complete. The operation manager treats the v2 installer's inactive registry publication (status=installed) as success; activation remains a distinct Batch 06 operation.
3. **Flutter operation consumer:** Desktop polls by operation ID, recovers the latest operation after navigation/relaunch, displays progress, and offers cooperative cancellation. Retrying requires fresh review and consent.
4. **Model compatibility API:** managed model IDs resolve to server-owned paths. The built-in GGUF inspector requires an explicit task; other formats require trusted registered inspectors. All runtime profiles are sourced only from the fresh signed Runtime Manifest v2 catalog.
5. **Candidate gating:** model-scoped review filters by runtime ID, version, target and candidate fingerprint from the compatibility result. Flutter disables the install/review CTA unless the response contains an exact installable signed candidate.
6. **Signed profile schema:** optional model_compatibility metadata is validated by the manifest parser and included in candidate fingerprint canonicalization. The unsigned manifest draft tool supports explicit profile declarations.

### Acceptance boundary and remaining gates

- This source slice does not provision release-owned trust roots, signed manifest endpoint, allowlisted artifact hosts, sequence-zero replay checkpoint, or real Runtime artifacts. The checked-in macOS acquisition config remains {}; live candidate review/download therefore remains fail-closed until release inputs are supplied.
- The consent provider additionally requires complete review provenance and a signed probe_policy for every package in the dependency closure. A compatibility declaration alone does not make a candidate installable.
- The built-in metadata parser is GGUF-only. Other formats require registered trusted inspectors; no concrete Safetensors/ONNX/Diffusers/video inspector is claimed by that implementation slice. Ollama/MLX-Gen lifecycle adapters and inference-router reassignment remain separate open work.
- installed means inactive package closure published; health check, activation, rollback and generation readiness remain separate.
- Backend restart recovery records an interrupted operation; it does not automatically resume download/install.
- Local Backend/Flutter validation is pending. Batch 07/08 remains OPEN until focused local suites and real signed-artifact model-to-generation acceptance are recorded.

## 2026-11-23 — Batch 06/07/08 implementation follow-up (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Batch 06/07: startup now invokes ownership-marker-based recovery for abandoned v2 installer staging/publication artifacts before serving requests. Recovery does not create storage or require trust configuration; unknown/unowned data is preserved. Existing signed probe, activation pointer, rollback and startup recovery gates remain unchanged.
- Batch 08: added an exact active-managed-runtime resolver and a separate managed GGUF generation endpoint. The endpoint accepts a managed model ID rather than a client filesystem path and requires the active runtime to match the current signed model-compatibility candidate exactly. The bundled llama.cpp inference endpoint remains a separate trust domain.
- Regression tests were added for owned-artifact recovery, active runtime resolution, managed inference dispatch and fail-closed startup state. They are pending local execution.
- This source work does not supply release trust roots, replay checkpoint, signed artifacts or signed probe policies. It does not complete MLX-Gen catalog/install lifecycle or Video Runtime integration; the current repository has no accepted distributable Video Runtime identity/artifact. Batch 06/07/08 final acceptance remains OPEN.

## Open-world model requirement discovery amendment (2026-11-23; SOURCE IMPLEMENTATION PARTIAL; VALIDATION PENDING)

### Product invariant

UMRMP MUST NOT define a closed product allowlist of model specialties, model formats, architectures, tasks, or inference engines. Users may download models from any specialty. The system discovers the execution requirements of each downloaded model and resolves them against trusted, host-compatible Runtime declarations.

The supported surface is extension-driven, not a promise that arbitrary opaque model bytes can always be understood or executed. A format/task/runtime becomes usable when a trusted inspector/adapter and a signed Runtime package declaration provide sufficient evidence.

### Required discovery flow

1. Resolve a downloaded model by an application-owned model ID. Never accept a caller-supplied filesystem path.
2. Inspect only regular files or package contents beneath the configured managed model root. Enforce path containment, symlink policy, bounded reads, archive/package limits and format-specific parser limits.
3. Determine the format through content evidence and/or a registered format adapter. File suffix is a hint, never proof of format or architecture.
4. Obtain architecture, task/specialty, required model capabilities, auxiliary assets and execution constraints from bounded metadata, a trusted model descriptor, or a registered inspector. Task MUST NOT be guessed from a filename or architecture. Missing or conflicting evidence yields an incomplete/unknown state.
5. Resolve model requirements only against Runtime capability declarations from a freshly verified signed Runtime Manifest v2 catalog for the exact host target.
6. Distinguish compatible candidates from installed, trusted, healthy, activated and inference-ready Runtime states. Compatibility alone MUST NOT enable installation or execution.
7. If a compatible signed candidate is absent from the installed inventory, return a model-scoped Runtime recommendation and route the user to Runtime Management. The install action remains candidate-bound, consent-gated and fail-closed.
8. After installation/activation, re-evaluate the same model ID and exact candidate identity; do not redownload the model or silently fall back to another trust domain.

### Extensibility contract

- Format inspectors are trusted application-owned adapters registered during application composition. Each adapter declares one validated open format identifier and returns typed requirements or an explicit incomplete/unsupported result. Adapters MUST NOT import, execute or instantiate the target inference Runtime during inspection.
- Format and task identifiers use bounded, normalized open namespaces. Built-in identifiers are conveniences, not a closed allowlist.
- Signed Runtime Manifest model_compatibility declarations use the same open identifier namespaces for formats, architectures, tasks and capabilities. Required format/task capability identifiers must be present in the signed declaration.
- Runtime discovery, candidate resolution and installation remain separate responsibilities. A discovered upstream engine, local daemon, bundled executable or arbitrary download is not automatically a trusted installable UMRMP candidate.
- A Runtime adapter owns its lifecycle and inference handoff. Existing bundled, external-daemon and managed-runtime trust domains MUST NOT be merged by aliasing IDs or executable paths.
- New inspectors and Runtime adapters can be added without changing the central compatibility algorithm. The central algorithm performs exact host/format/architecture/task/capability matching and does not choose a candidate by guess or popularity.

### Fail-closed states

At minimum, the model readiness result distinguishes: inspection_rejected, unsupported_format, metadata_invalid, requirements_incomplete, no_compatible_runtime, compatible_runtime_not_installed, runtime_installed_inactive, runtime_activation_failed, and ready. The API may expose additional stable reason codes, but MUST NOT collapse unknown requirements into a compatible result.

### Source implementation recorded on main

- ModelFormat and ModelTask accept validated open identifiers while preserving existing built-in values.
- ModelInspector recognizes normalized extension identifiers without claiming that recognition proves the file format.
- ModelRuntimeInspector accepts trusted format adapters through explicit dependency injection. The Runtime consent provider exposes an application-composition registration method; registration is not available through HTTP or model metadata.
- The model compatibility API and Desktop service no longer impose a fixed task allowlist.
- Signed Runtime Manifest v2 compatibility declarations no longer restrict formats/tasks to the former built-in set.
- Regression tests were added for a new task identifier, an injected format inspector and signed diffusers/video_generation capability declarations.

### Remaining implementation and acceptance work

This source slice establishes open identifiers and the trusted inspector extension point; it does NOT yet make every downloaded model package discoverable or executable. The current managed inventory/API path still has GGUF-oriented assumptions, and no concrete additional format adapter is registered by default. The download-completion-to-model-readiness handoff, generic package inventory, task/descriptor provenance, Runtime adapter lifecycle registration, UI recommendation/return flow and inference dispatch must be completed before claiming the product flow end-to-end. Real signed Runtime packages, release trust/replay inputs and local Backend/Desktop validation remain separate gates. Batch 08 remains OPEN; validation is pending.

## 2026-11-23 implementation addendum — download-to-inference handoff (SOURCE COMMITTED; VALIDATION PENDING)

The following source flow is now implemented for model formats with a registered bounded inspector and a registered runtime inference adapter:

1. **Discovery search:** Hugging Face discovery searches without a fixed pipeline/task filter. Specialty labels are derived from the source-declared pipeline tag; model names and tags are not used to guess a task.
2. **Pinned package review/download:** generic non-GGUF repositories are exposed as revision-pinned model packages. The complete selected file set must have a known size and verified source digest. The server obtains pipeline tag, architecture/model type, library and tags from the pinned Hub revision; clients cannot submit or override this metadata.
3. **Durable package publication:** source metadata is bounded/normalized and stored in the durable task journal and atomic completion marker beside the verified package files.
4. **Managed inventory:** the generic inventory exposes one stable model identity per package revision (`repo_id@revision`), its selected primary artifact, detected extension and source-declared task metadata. It does not accept caller-supplied paths.
5. **Format inspection:** GGUF continues through its bounded parser. A Safetensors inspector validates the bounded header/data offsets and obtains one unambiguous architecture from the package's adjacent `config.json`. Other formats remain unsupported until a trusted format inspector is registered.
6. **Runtime matching:** the exact format, architecture, task and capability requirements are compared against the freshly verified signed Runtime v2 catalog and exact host target. The application Runtime capability set is derived from registered trusted inference adapters; it is not a fixed engine allowlist.
7. **Runtime Management handoff:** after package completion the Desktop selects the same managed model identity, imports its source task metadata, and automatically requests compatibility. The task field remains editable for an explicit user-verified value when source metadata is absent; it is never guessed from the model name.
8. **Candidate review/install:** only signed candidates for which the application has a registered matching inference adapter are presented for model-scoped consent. Existing provenance, dependency closure, signed probe policy and explicit approval gates remain mandatory.
9. **Model Ready:** after activation the Desktop re-runs compatibility for the same model identity. The API reports `ready` only when the exact active runtime identity/fingerprint/host target matches and a trusted adapter supports the model format and task.
10. **Inference:** the generic managed inference endpoint dispatches only through the adapter registered for the exact active runtime. The existing GGUF text-generation adapter remains registered. A missing adapter fails closed; there is no fallback to another runtime or trust domain.

### Implemented adapter baseline and limits

- Concrete inspectors currently registered: GGUF and Safetensors.
- Concrete managed inference adapter currently registered: `llama.cpp-cli` for GGUF `text_generation`.
- Safetensors discovery can resolve metadata, but it is not inference-ready unless a matching signed Runtime candidate AND a trusted application inference adapter are supplied.
- ONNX, PyTorch pickle/bin, Diffusers-specific packages, video engines and other formats/tasks require their own bounded inspector and runtime adapter. No engine is inferred from a model name, file suffix alone, publisher tag or specialty.
- The generic package path is not a promise that arbitrary model bytes are self-describing or executable. A source-declared pipeline tag is pinned publisher metadata, not a trusted instruction; compatibility is still fail-closed and signed Runtime declarations are authoritative for engine capabilities.
- Real release trust/replay configuration, signed runtime artifacts, package probes, OS process isolation (ADR-104/105), local backend/Desktop validation and actual packaged inference remain acceptance gates.

**Status:** Download → metadata discovery → generic inventory → compatibility → adapter-aware candidate recommendation → activation re-check → generic adapter dispatch is wired for the registered adapter set. Arbitrary-format coverage and production acceptance remain OPEN. This source change has not been locally validated by the assistant; do not mark Batch 08 PASS.

## 2026-11-23 — Model package artifact and task provenance rules

- Generic model package inventory MUST NOT choose a primary model file by largest-file heuristics. A runnable artifact must be selected from a format that has a registered bounded inspector, with exact package-root containment and recorded size validation. If the package has no supported artifact or has ambiguous supported formats, it remains discoverable but has no runnable path.
- For the current application composition, package-level primary artifact selection is limited to GGUF and Safetensors because those are the registered inspection formats. This is an implementation boundary, not a closed product format allowlist. New inspectors extend the supported set.
- A pinned source pipeline_tag is authoritative. A client-supplied task may fill a missing source task only as an explicit user-provided identifier; it MUST NOT override a present pinned task. Conflicts fail with MODEL_TASK_SOURCE_MISMATCH.
- Preserve canonical task identifiers exactly, including hyphens. Display formatting must never mutate identifiers used for compatibility or execution.
- An unsupported/incomplete package may appear in Downloaded Models and Runtime Management, but cannot be reviewed for installation or sent to inference until a trusted inspector resolves a primary artifact and requirements.

Implementation status: Source and regression tests committed on main; local validation pending. The registered managed inference adapter remains GGUF text_generation through llama.cpp-cli; no additional inference support is implied.

### Pinned task metadata integrity

A present source task field is authoritative only when it is a valid normalized open task identifier. Malformed non-null source task metadata MUST fail closed; it cannot be bypassed by submitting a different client task. A client task can be used only when the pinned source task is absent. A conflicting client task returns MODEL_TASK_SOURCE_MISMATCH.


## 2026-11-23 — ADR-107 generic download-to-inference validation record

The current application implementation described above has developer-reported focused local validation at source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862`:

- Backend: 227 focused unittest tests passed; targeted compileall over 23 files completed without errors; Ruff passed on 15 files.
- Desktop: model presentation tests 15/15 passed; native inference service tests 95/95 passed; Dart formatter check reported four files with zero changes after formatting; Flutter analysis reported 69 info-level diagnostics and no warnings/errors.

This evidence validates the focused regression slice only. It does not make the open-world contract a promise of universal format or engine support. GGUF text generation through `llama.cpp-cli` remains the only registered managed inference adapter; Safetensors is inspection-only in the current application composition. Production trust/replay configuration, signed Runtime packages/probes, platform-native isolation and packaged end-to-end inference remain separate acceptance gates. Batch 08 remains OPEN.
