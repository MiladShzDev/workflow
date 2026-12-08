## 2026-12-08 — Existing stable-diffusion.cpp startup reconciliation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

After installer-owned abandoned-publication/staging recovery, Backend startup inspects only the ManagedRuntimeRegistry record for the exact `stable-diffusion.cpp` macOS arm64 CPU target. It proceeds only when exactly one record exists and its persisted source metadata binds it to the allowlisted `leejet/stable-diffusion.cpp` release, expected release asset URL/name, release tag, candidate-derived package directory and `sd-cli` entrypoint. The package directory and executable must be real non-symlink filesystem objects inside the configured managed runtime root.

The exact registered executable is re-run through the same bounded, shell-free `sd-cli --help` probe and Wan option-surface checks used at install time. On success, the existing Registry identity is marked active. No download, archive extraction, release lookup, filesystem scan for arbitrary binaries or storage provisioning occurs. If the probe fails or the registered executable is unavailable, an already-active record is deactivated fail-closed. If multiple versions are registered, startup reports an ambiguous state and does not choose one. Other runtime IDs and targets are untouched. A publisher digest status of `not_provided` remains explicitly unauthenticated.

This startup reconciliation is local-only and does not establish model-load or real Wan generation readiness. Local Backend tests/Ruff and macOS startup smoke validation remain pending.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing RuntimeManifestV2Installer now has a source-specific native archive strategy for stable-diffusion.cpp, reusing the official GitHub release acquirer, one-time Runtime consent, durable install operation, managed install lock, private staging, publication marker, atomic rename and ManagedRuntimeRegistry. The supported install target is currently macOS arm64 with a conservative CPU compatibility target.

The official macOS CI workflow builds universal arm64/x86_64 sd-cli and sd-server executables but does not pass -DSD_METAL=ON; that stable-diffusion.cpp option defaults to OFF. The GGML submodule independently defaults its generic Metal backend ON on Apple, so a generic Metal backend may be present even though the stable-diffusion.cpp custom Metal extension is not explicitly enabled. Until the exact release binary is smoke-tested for Metal execution, MYAGENT registers it with the conservative darwin/arm64/cpu/macos-arm64 target. The archive validator confirms an arm64 Mach-O slice.

The official release resolver admits only the allowlisted leejet/stable-diffusion.cpp repository and a matching sd-…-bin-Darwin-macOS-…-arm64.zip asset. After explicit approval, Backend re-resolves the exact latest release and installed-version baseline, downloads the exact asset, checks byte count and SHA-256, and checks GitHub's publisher digest when present. If upstream omits a publisher digest, the locally computed SHA-256 is integrity evidence only; trust remains upstream_release_metadata_only, not a MYAGENT signature or publisher-authentication claim.

The native archive extractor rejects traversal, duplicate paths, links/special files, excessive entries/unpacked size, and non-arm64 Mach-O executables. It requires one executable sd-cli. Before publication, the installer runs the exact staged executable through RuntimeProbeRunner with shell disabled, a minimal explicit environment, a 10-second timeout and bounded output; the probe requires a successful `--help` response exposing the Wan video options used by the adapter (`--diffusion-model`, `--vae`, `--t5xxl`, `--video-frames`, `--cfg-scale`). Only after that probe succeeds does one `ManagedRuntimeRegistry.register_and_activate` transaction publish the record and mark the exact version active. For a new install, a failed probe leaves no Registry record and does not change the prior active Runtime. An existing inactive record remains inactive on probe failure; an existing active record that fails its re-probe is deactivated fail-closed. Existing installations are re-probed before being marked active. No model weights, VAE, text encoder or other model components are downloaded as part of engine installation. This establishes CLI health and declared option-surface compatibility only; it does not prove that a particular Wan checkpoint loads or that video generation succeeds.

Upstream references: https://github.com/leejet/stable-diffusion.cpp, https://github.com/leejet/stable-diffusion.cpp/releases, https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/build.md, https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/wan.md.

The native Service may dispatch the existing closed Worker command protocol only in Swift `DEBUG` builds. Release/Profile compile the Service execution gate as false. The Service reports `execution_enabled=true` only when the App Group stage is available and the exact Team-signed Worker passes signature/entitlement verification plus effective App Sandbox, inherited sandbox, no-network-client and managed-CPython readiness checks.

Backend does not infer execution from its own build mode or an environment variable. It launches the app-bundled OfflineRuntimeClient capability probe and requires the exact Debug status and complete bounded diagnostics. Direct PyPI Diffusers consent is non-installable by default and is rechecked before one-time approval consumption. The existing owner-bound stage, verified wheel descriptors, fixed Create → Install → Validate order, local-only pip arguments, bounded process lifecycle, output manifest/chunk validation and Installer-owned publication remain mandatory.

No arbitrary executable, shell, path, argument, environment or network access is introduced. Release/Profile execution and Registry publication through this route remain closed. Local target-Mac and real installation validation are pending.

---

## Batch 3 — verified App Group → private Worker workspace handoff (SOURCE IMPLEMENTED; MACOS VALIDATION PENDING)

After the XPC stage's exact wheel inventory and digest verification, `verifyStage` creates a fresh workspace under the XPC Service's private temporary directory. It copies only declared wheel files through descriptor-relative no-follow file operations, verifies source and destination SHA-256, enforces regular-file ownership/link-count/mode/size, uses bounded 64 KiB I/O, fsyncs the files/directories, and writes a 0600 owner marker containing the exact original install request. The workspace contains private `wheels/`, `tmp/`, and `home/` directories; no caller-supplied path or App Group path is passed to the Worker. Aggregate wheelhouse size is bounded to 2 GiB.

The existing `discardStage` lifecycle removes the request-owned Worker workspace before removing the matching App Group stage. Cleanup is descriptor-relative and does not follow symlinks; the owner marker is retained when bounded cleanup cannot complete.

This is staging only. The XPC Service still exposes no Worker command-dispatch method, does not enforce create → install → validate state, and does not transfer a completed Runtime output. `execution_enabled=false`; package execution, managed Installer integration, Registry publication and activation remain closed. New RunnerTests source covers exact copy/modes/marker/cleanup, symlink-root rejection, owner-marker mismatch retention and aggregate-size rejection. macOS Xcode/XCTest validation for this source revision is pending.

---

## Worker command execution boundary — source implemented; XPC dispatch pending

The embedded Worker source now defines a fixed command planner for `create_environment`, `install_wheels` and `validate_environment`. It uses only the app-bundled CPython 3.14.10 executable or the validated venv interpreter; installs only declared wheel files with pip index/dependency resolution disabled; and validates the environment with `pip check` plus fixed imports. The Worker accepts a bounded request from stdin, validates the exact Team-bound XPC Service parent and sandbox entitlements, re-verifies wheel file metadata and SHA-256, and launches subprocesses without a shell using a request-wide deadline, process-group termination and bounded stdout/stderr.

This is Worker-side source only. The XPC Service still exposes no execution method and launches only the read-only protocol probe. Service-owned stage/workspace preparation, sequence enforcement, output transfer, managed Installer integration and target-host confinement acceptance remain pending. `execution_enabled=false`; package execution and Registry publication remain closed. Local macOS Xcode/XCTest validation of this source revision is pending.

---

## Managed CPython readiness invariant — process startup

In addition to pinned provenance, no-follow bundle layout and ARM64 Mach-O checks, Worker readiness requires the fixed app-bundled CPython interpreter to complete `--version` with exit status zero and exact output for the pinned 3.14.10 release. The probe has fixed argv/environment/cwd, bounded output and a one-second process deadline with termination escalation. No package code is executed. This is not authorization for environment creation or wheel installation; those commands, validated output transfer, confinement and Registry activation remain closed gates.

---

## Managed interpreter readiness invariant

A Worker readiness response requires the pinned managed CPython provenance and a no-follow inspection of both `python3.14` and `libpython3.14.dylib` Mach-O headers. Both must be 64-bit little-endian ARM64 binaries; provenance metadata alone is insufficient to establish the extracted executable architecture. This preflight does not execute CPython or authorize package execution. Runtime command dispatch, bounded output transfer, confinement validation and Registry activation remain separate closed gates.

---

## Batch 3 — Managed CPython Worker readiness prerequisite

The embedded Worker readiness probe must validate the dedicated runtime at the fixed app-relative `Contents/Resources/managed-cpython` location. It rejects symlinked path components and requires the executable `python/bin/python3.14`, `libpython3.14.dylib`, CPython license notice, and an exact bounded `PROVENANCE.json` matching the pinned Python Build Standalone 20261124 asset (ID `788331023`, 27,090,882 bytes, SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`, CPython 3.14.10, macOS arm64, GIL-enabled). Provenance is read from a no-follow regular-file descriptor and capped at 4 KiB. `worker_ready` requires this check in addition to the existing sandbox-inheritance and no-network entitlement checks.

This is a readiness prerequisite only. It does not execute CPython, validate imports or network denial, implement pip dispatch, transfer Runtime output, or authorize package execution. `execution_enabled=false` and the managed Installer fail-closed gate remain mandatory until the complete signed macOS execution/output-transfer lifecycle is validated.

---

## 2026-12-03 — Worker wheel descriptor exact-key enforcement

The shared Worker request decoder now requires every wheel descriptor to contain exactly `filename`, `size_bytes`, and `sha256`; unknown or missing nested fields and non-object entries are rejected before Codable decoding. This supplements the existing exact top-level request schema. Source commit: `ca92226fd5d89cd0250df4390faf8370715f55ec`; Runner regression source: `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. This is protocol hardening only; it does not dispatch package commands or authorize execution. Full macOS XCTest remains pending and `execution_enabled=false` remains mandatory.

---

## Batch 3 — Worker readiness versus execution authorization

The macOS XPC capability worker_ready flag may be true only after the fixed embedded Worker passes strict nested-code signature/Team-ID and static entitlement validation, and a bounded child-process probe reports the expected App Sandbox, sandbox-inheritance and no-network-client entitlement state. This readiness signal is diagnostic capability discovery only. It MUST NOT authorize package execution: execution_enabled remains false until the bounded install command protocol, exact wheel transfer/output transfer, worker execution lifecycle, network denial and filesystem confinement have been implemented and validated on a supported signed macOS host. The Backend installer must continue to fail closed.

Detailed native implementation boundary: docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md.

---

## Batch 3 — Native Worker request protocol source contract (execution disabled)

The shared Worker protocol source defines a versioned, bounded request envelope with exact fields, a closed command enum, opaque request/stage identifiers, a bounded timeout, and a sorted, unique wheel-filename inventory. Wheel entries are basename-only `.whl` names; arbitrary paths, executables, shell commands, unknown fields and unknown commands are rejected. The request schema is used by XPC prepareStage/writeWheelChunk/verifyStage/discardStage for private stage ownership, wheel transfer and digest verification, but it is not yet dispatched to the Worker for package execution. The service must continue to fail closed until validated output transfer, bounded Worker command dispatch, process cancellation/timeout, and target-host confinement tests are implemented and accepted.

Detailed schema and current implementation boundary: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — Inherited worker executable scaffold (NOT AN EXECUTION CAPABILITY)

The Xcode project builds a separate `OfflineRuntimeWorker` command-line executable as a dependency of `OfflineRuntimeService` and embeds it in the XPC service Executables directory with code-sign-on-copy. Its dedicated entitlement file declares App Sandbox and `com.apple.security.inherit` only.

The invocation contract is factored into `OfflineRuntimeWorkerProtocol`, compiled into both the worker and RunnerTests. It accepts exactly `--protocol-version` and returns a fixed protocol-v1 identity response bounded to 512 bytes with `execution_enabled:false`; all other argument shapes fail closed. Regression source covers the allowed and rejected argument forms; XCTest has not run. The worker remains probe-only and does not invoke CPython, pip, a shell or package code. The service now validates the fixed nested Worker signature and static entitlement allowlist, then launches the Worker with only `--protocol-version` and validates its bounded runtime entitlement response. `worker_ready` may become true after those checks; `execution_enabled` remains false and no install command or staging write is authorized.

Worker signature/effective-entitlement verification, fixed-path launch, bounded XPC command schema, timeout/cancellation/resource controls, App Group staging transfer, Backend adapter and macOS integration validation remain required. The existing managed Runtime installer, consent, inactive Registry publication and recovery remain the sole lifecycle authority.

## 2026-12-05 — Debug-only XPC execution and capability reporting (SOURCE COMMITTED; VALIDATION PENDING)

## 2026-12-02 — Native XPC service foundation (EXECUTION NOT ENABLED)

The macOS Runner project now defines and embeds `OfflineRuntimeService.xpc` as a dedicated XPC service target. The service has App Sandbox plus the macOS team-prefixed App Group entitlement `<Team ID>.dev.miladshz.myagent.offline-runtime`; it has no network-client/server, user-selected-file or automation entitlement. Runner Debug/Profile/Release declare the same team-prefixed App Group. The identifier is derived from and checked against the signing Team ID; macOS does not require this identifier form to be registered or provisioned. Runner and service use reciprocal Apple-rooted code-signing requirements bound to their exact bundle identifiers and the same ten-character Team ID; absent/invalid Team ID rejects the handshake (ad-hoc builds remain unavailable).

The service exports `getCapabilities`, `prepareStage`, `writeWheelChunk`, `verifyStage` and `discardStage`. Capability discovery validates the embedded Worker signature/entitlements and bounded runtime entitlement probe. `prepareStage` creates a private App Group stage whose owner marker contains the exact request bytes. The request binds the stage to a 64-hex bundle fingerprint and a sorted inventory of at most 128 wheel descriptors (`filename`, `size_bytes`, `sha256`), with each wheel capped at 2 GiB. `writeWheelChunk` enforces sequential offsets and a 256 KiB chunk limit, writes with no-follow semantics, and verifies the full-file SHA-256 on the final chunk. `verifyStage` checks the exact stage inventory, file metadata, sizes and digests before returning verified. `discardStage` requires an exact owner-marker match and performs bounded recursive cleanup without following symlinks. `worker_ready` reflects the signature/runtime probe; `execution_enabled=false` remains invariant. No package code is executed.

See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`. App Group registration/provisioning for the signing Team, fixed CPython execution protocol, validated output transfer, Backend adapter and macOS build/signing/effective-entitlement/XPC integration validation remain pending. Diffusers installation remains BLOCKED.

---

## 2026-12-02 — Dedicated CPython runtime prerequisite (ADR-130)

### Artifact selection revision (supersedes the full-archive choice above)

Use the immutable Python Build Standalone release `20261124` GIL-enabled CPython 3.14.10 ARM64 `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882`, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. The developer reported that the locally computed digest matches the official release asset digest. Do not acquire the full archive for runtime packaging.

The install-only archive omits `PYTHON.json`; provenance is therefore the immutable release/tag, exact asset name/ID/size and pinned publisher digest. The packager MUST verify the digest before extraction, validate archive paths and links, retain applicable CPython/pip/dependency license notices, and stage only the required runtime tree. The user-supplied local probes confirmed arm64 Mach-O, macOS 11.0 minimum deployment target, core imports, venv/pip and relocation. These do not replace the remaining license/SBOM completeness review, native dependency closure review, app signing or XPC/App Sandbox integration validation.

The macOS offline installer MUST use a dedicated CPython 3.14 arm64 runtime bundled inside the signed MyAgent app. It MUST NOT use PyInstaller's frozen `sys.executable` as a Python CLI and MUST NOT depend on a developer's Homebrew/system Python path.

The selected acquisition artifact is `astral-sh/python-build-standalone` immutable release `20261124` (verified release commit `48d61fcd7d85d7013b95576f62f779008c316a63`), GIL-enabled CPython 3.14.10 ARM64 `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882` bytes, publisher-declared SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. Canonical release: `https://github.com/astral-sh/python-build-standalone/releases/tag/20261124`. The full `pgo+lto-full.tar.zst` archive (asset ID `788331076`) is not selected. The install-only archive omits `PYTHON.json` and build metadata; provenance MUST therefore bind the immutable release, exact asset name/ID/size and publisher digest. Packaging MUST independently verify SHA-256 before extraction, reject unsafe archive paths/types/links, preserve required CPython/pip/dependency license notices, and stage only the runtime tree. It MUST NOT ship build artifacts. Developer-supplied local evidence reports digest match, arm64/macOS 11.0 Mach-O, core imports, venv/pip and relocation; complete license/SBOM, dependency-closure, packaging, signing and XPC validation remain pending.

The XPC service may execute only this bundled interpreter. All package-controlled execution remains inside the no-network XPC sandbox, and all mutable installation state remains inside the dedicated App Group staging area. No unpinned download, host Python fallback, PyInstaller bootloader invocation, root-wide read permission or unsandboxed fallback is permitted.
## 2026-12-02 — Required macOS offline execution boundary (ADR-129)

The current Seatbelt implementation remains fail-closed. A broad root read rule (`subpath "/"`) or unrestricted `file-read*` is diagnostic-only and MUST NOT be used for production package execution. No unsandboxed fallback or Linux-container substitution is permitted for the macOS arm64 wheel bundle.

The target packaged implementation is a dedicated XPC isolation service with App Sandbox enabled and no network-client entitlement, the macOS team-prefixed App Group `<Team ID>.dev.miladshz.myagent.offline-runtime` containing only offline-install staging, and a separately signed worker that inherits the service's sandbox. Runner and service entitlements now reference this same App Group; the service only reports container availability and does not yet write to it. The service/worker protocol MUST be bounded and command-allowlisted; it must reject arbitrary executables, shell commands, environment variables, staging roots and output paths. The Backend may dispatch package execution only after the installed helper's code signature and effective entitlements are verified. Debug/source-checkout mode remains blocked unless it can use the same isolation boundary.

This is an architecture direction, not an implemented or validated capability. The existing installer must continue to reject package execution until the native helper, signing, IPC, stage transfer, timeout/cancellation, network denial, and filesystem-boundary tests pass on a supported macOS host.
## 2026-12-02 — Seatbelt exact Python symlink metadata scope

The macOS offline package sandbox may grant `file-read-metadata` on exact symlink vnode components traversed by the verified host Python executable, including the configured CPython BINDIR alias, when required by interpreter bootstrap. Symlink components are discovered with no-follow metadata inspection (`lstat`) and are emitted as exact literal paths. This does not grant file contents, a Homebrew subtree, additional executable paths, network access or writes outside the private staging root. The change remains subject to developer-local macOS integration validation; the installer stays fail-closed until that validation and the remaining wheel-review gates pass.

## 2026-12-01 — Offline validator test lint follow-up

The developer reported 11 focused tests passing, with one Ruff I001 import-order finding in the test module. The import order was corrected without changing validator behavior. Local retest and actual wheelhouse validation remain pending; no installability or Runtime activation claim is made.

---

## 2026-12-01 — Disposable Diffusers validator: per-stage subprocess isolation

A macOS sandboxed subprocess exit of `-6` with an empty log is treated as an unresolved abort, not as evidence of a particular wheel failure. The validation CLI now runs a sandboxed Python/pip preflight before installation and invokes pip separately for each exact wheel. Failure diagnostics include the stage, wheel filename when applicable, executable and terminating signal, with bounded output. This improves fault localization while preserving `--no-index`, network denial, disposable-venv scope and the rule that no managed Runtime is activated. Local retest is pending; this diagnostic change does not establish package security or installability.

---

## 2026-12-01 — CLI exception-boundary lint correction

The outer CLI boundary intentionally catches unexpected exceptions to ensure diagnostics are sanitized and bounded rather than emitting raw tracebacks or local paths. A narrow BLE001 suppression with rationale documents this deliberate boundary; it does not widen catches inside validation logic. Local Ruff, compileall, diff-check and real wheelhouse validation remain pending.

---

## 2026-12-01 — Offline validator diagnostic visibility follow-up

A second developer-reported real wheelhouse attempt still returned only the generic offline_install_command_failed token. The validator now includes the sandboxed subprocess exit status when the captured output log is empty. The CLI also preserves bounded diagnostic text for unexpected ordinary exceptions, while redacting home/input paths, common local filesystem paths and URLs. A focused regression covers unexpected exception redaction. These changes improve diagnosis only; they do not establish offline installation success. Focused local checks and the actual wheelhouse retry are pending.

---

## 2026-12-01 — Offline validator failure diagnostics and regression fixes

Developer-reported first run on macOS CPython 3.14: focused pytest had 2 failures / 5 passes, Ruff had three findings, and the actual disposable install attempt exited with the generic offline_install_command_failed status. The failure reason was not captured in the first implementation.

The validator source now rejects duplicate project names explicitly (rather than relying on wheel filename uniqueness), captures only the final bounded subprocess-output tail inside the disposable sandbox, redacts URLs and local paths before surfacing a failure detail, and retains process-group timeout cleanup. The regression test now compares the canonical resolved temporary path used by sandbox-exec. The CLI avoids a Ruff import-order suppression and the nested test context was flattened.

These are source fixes only. No local rerun has yet been reported for this revision. The actual installation result remains FAILED/UNDIAGNOSED from the prior run; rerun focused tests and static checks first, then retry the disposable validation only after they pass. Do not interpret improved diagnostics as installation success or security approval.

## 2026-12-01 — Diffusers disposable offline-install validation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The separate validation command backend/scripts/validate_diffusers_offline_install.py validates the exact builder archive in a disposable CPython 3.14 virtual environment. It is intentionally distinct from the production managed installer: it does not use the managed Runtime root, publish a Registry record, write an active pointer, or activate a Runtime.

The validator requires an explicit --acknowledge-unreviewed-wheel-execution flag because wheel installation and import execute package-controlled code. It verifies the builder audit schema, target, archive filename/size/SHA-256, exact wheel inventory, each wheel's project/version/filename/size/SHA-256 and pinned root versions before extraction. It rejects extra/missing archive members, compressed members, symlinks/special files, duplicate names and path mismatches.

All installation and smoke subprocesses run through macOS sandbox-exec with a deny-default profile and an explicit deny network* rule. Writes are restricted to the temporary validation root; readable paths are restricted to OS/Python runtime paths and that temporary root. Missing sandbox support fails closed. The temporary venv uses copied interpreter files and is removed after the run.

The offline checks are: direct-wheel pip install --no-index --no-deps --only-binary=:all:, pip check, exact distribution versions, imports of Torch/Diffusers/Transformers/Accelerate, CogVideoXPipeline, MPS built/available checks, and a synthetic two-frame MP4 export smoke. The JSON report records that the Registry was not modified and Runtime was not activated; publisher identity, security approval, installability and activation eligibility remain false.

Run from backend/ after local tests pass:

    python scripts/validate_diffusers_offline_install.py \
      --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip \
      --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json \
      --output artifacts/diffusers-macos-arm64-cp314-build1/offline-install-validation.json \
      --acknowledge-unreviewed-wheel-execution

This command deliberately executes unreviewed wheels only after the operator supplies the explicit acknowledgement and only inside the network-denied temporary sandbox. That acknowledgement is not a security approval. Local tests, Ruff, compileall, diff-check and the actual target-host validation have NOT yet been run; no installation PASS is claimed.

---

## 2026-11-29 — llama.cpp native GitHub Release archive installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`RuntimeManifestV2Installer.install_llama_cpp_release()` is a source-specific native archive strategy for the official `ggml-org/llama.cpp` repository and exact macOS arm64 Metal target. It does not install Python packages or create a virtual environment.

- The reviewed release asset is re-resolved after consent and downloaded only after the one-time approval is consumed.
- The downloader enforces the official repository/release URL, bounded HTTPS redirects, exact byte count, local SHA-256 and GitHub's publisher digest when present.
- The archive extractor streams TAR.GZ/ZIP members into private staging. It rejects absolute/traversal paths, duplicate entries, hard links, special files, unsafe or escaping symlink targets, symlink cycles, oversized member counts and excessive expanded bytes. Relative TAR symlink aliases are accepted only when their target chain resolves to an archive-contained regular file; aliases are materialized as independent regular-file copies, so published Runtime trees contain no symlinks or hard links. ZIP symlink entries remain rejected. Exactly one executable `llama-cli` entrypoint is required and its Mach-O header must contain the arm64 CPU type; any Mach-O payload with no arm64 slice is rejected. Exact asset URL and byte size are persisted alongside the release tag and digest provenance in the Registry.
- The managed installer reuses the shared install lock, private staging ownership, publication marker, fsync, atomic directory rename, Registry transaction and crash recovery. The Registry stores `source_kind=direct_upstream_release`, release/asset provenance and digest semantics; no signed Manifest v2 fields are fabricated.
- The installed Runtime remains inactive. Activation, adapter readiness, model loading and inference are separate lifecycle gates.

Download failures are exposed only as bounded reason codes: timeout, connection, read/write, protocol, proxy, network, and local-storage permission/capacity/I/O categories. Raw transport exception messages, URLs, paths and response bodies remain private. Temporary partial files are removed on failure.\n\nTrust remains `upstream_release_metadata_only`. A publisher-provided SHA-256 is compared with the downloaded bytes. If absent, the local digest is not publisher authentication. No MYAGENT signature or publisher identity proof is inferred.

Source commits: `f3deb3a1`, `df0d8550`, `27b1602d`. Focused local tests, Ruff, compileall and root diff-check are pending; no PASS is claimed.

---

## MLX-LM wheelhouse acquisition timeout diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The consent-gated MLX-LM wheelhouse downloader retains its existing 300-second total acquisition deadline, 30-second per-request timeout, sequential download order, 128-package / 1 GiB aggregate bounds, per-wheel SHA-256 verification and atomic staging publication. On total-deadline expiry, the Backend now returns a bounded, URL-free diagnostic object: current canonical project, completed/package counts, current and total expected/received byte counts, elapsed seconds and configured deadline. The diagnostic excludes artifact URLs, response bodies, credentials and file contents. Partial staging is still removed and no incomplete wheelhouse is published. This is diagnostic instrumentation, not a timeout increase or a claim that the live PyPI transfer succeeds. Focused local validation is pending; see `docs/history/VALIDATION_LOG.md`.

---

## ADR-123 Phase II Batch 4 — MLX-LM Direct Upstream wheelhouse installation (FOCUSED LOCAL VALIDATION PASS; LIVE SMOKE PENDING)

Implementation: `RuntimeManifestV2Installer.install_mlx_lm_wheelhouse()` in `backend/agent/inference/runtime_manifest_v2_installer.py`. This is a source-specific strategy within the existing installer, not a second installer.

- Exact Runtime identity: `mlx-lm`; target `darwin/arm64/metal`; CPython only, with Python 3.11–3.14 target handling.
- The wheelhouse contract pins the root distribution `mlx-lm==0.32.2`, validates the active dependency closure, rejects incompatible wheel tags and enforces package/aggregate resource bounds.
- The resolver negotiates the PEP 691 JSON Simple API to enumerate bounded non-yanked wheel-version candidates, then uses version-specific official PyPI JSON metadata to select the compatible binary wheel closure. It does not enumerate the unbounded project-level release-history JSON response. Acquisition streams actual bytes into private staging and checks exact sizes and SHA-256 values against the freshly resolved PyPI file metadata before publishing a complete wheelhouse.
- Pinned root-release and dependency version-release metadata retain an 8 MiB fail-closed response ceiling. Dependency PEP 691 Simple Index responses use a separate 16 MiB ceiling to accommodate large file listings such as `pydantic-core`; the ceiling remains bounded and is additionally constrained by the 16,384-file index limit, 2,048-version limit, 32-candidate limit, request/package limits and 120-second resolution deadline. Distinct API error codes identify the resolver stage. For a Simple Index oversize failure only, the API detail returns the canonical dependency project name, observed/declared response bytes and configured limit. No response body or URL is exposed.
- Candidate identity binds the exact Runtime, target, Python version and wheelhouse fingerprint. Review/approval re-resolves the current upstream metadata and rejects stale candidate or wheelhouse identity.
- The existing one-time consent and durable install-operation lifecycle are reused. The installer revalidates the exact candidate and wheelhouse before creating a managed CPython virtual environment.
- Pip receives only explicit wheel paths and runs offline with `--no-index --no-deps --only-binary=:all:`; dependency resolution is not delegated to pip and no package index is available during installation.
- Installation verification checks the installed package closure/versions. The existing atomic staging, publication marker/recovery and Registry transaction publish the installed package inventory as an inactive `mlx-lm` Runtime record.
- Provenance is `source_kind=direct_upstream_pypi` with the PyPI upstream and exact wheelhouse/Python identity. No synthetic Manifest v2 sequence/digest or package archive digest is created. PyPI metadata digest matching is not publisher identity verification: `publisher_identity_verified=false` and `signed_candidate_bound=false`.

This install strategy does not activate the Runtime, run Adapter health/readiness, load a model or perform inference. Import/version/package checks are install-time verification only. Live acquisition and a real target-host managed installation smoke remain pending; Batch 5, Batch 6 and Batch 7 remain separate lifecycle gates. Developer-reported macOS focused validation at `1423e12d0cf236f78ac31a663be6c7075737439c` passed 28 Backend resolver/API tests, targeted Ruff and compileall, 124 focused Flutter service tests, and repository-root `git diff --check`. The Simple Index diagnostic change is source-validated, but another live PyPI review is still required to identify the oversized dependency; see `docs/history/VALIDATION_LOG.md`.

---

## ADR-123 Phase II Batch 4B5 — OpenVINO Direct Upstream wheelhouse installation (FOCUSED LOCAL VALIDATION PASS)

Implementation: `RuntimeManifestV2Installer.install_openvino_wheelhouse()` in `backend/agent/inference/runtime_manifest_v2_installer.py`. This is a source-specific strategy inside the existing installer lifecycle, not a parallel installer.

- Requires the exact Direct Upstream candidate and current PyPI release set for CPython 3.11–3.14 on macOS arm64 CPU; revalidates the candidate fingerprint and the complete wheelhouse before staging.
- Rechecks every wheel's regular-file status, declared size and SHA-256 against the freshly resolved PyPI release metadata before invoking pip.
- Creates the managed environment with the measured CPython executable and `venv --copies` inside the installer's private owned staging directory.
- Installs only the exact wheel paths with `pip install --no-index --no-deps --only-binary=:all:`; dependency resolution is not delegated to pip and no network index is available. Runs `pip check` and verifies the installed distribution versions plus OpenVINO imports.
- Bounds the wheel closure to 128 packages / 1 GiB and the staged environment to 4 GiB / 200,000 filesystem entries. The venv, pip install, pip check and import/version probe have explicit command deadlines; cancellation terminates the owned subprocess process group.
- Uses the existing staging ownership marker, package-tree fsync, atomic directory rename, publication marker/recovery and Registry transaction. It publishes exactly one inactive `openvino` record with the complete installed distribution version map and Direct Upstream provenance. Manifest sequence/digest and package archive digest remain null.
- The one-time approval is consumed only after fresh PyPI/wheelhouse/candidate and installed-baseline revalidation. A failed operation does not restore consumed consent; a new review is required.

The install-time import/version probe is not the Runtime Adapter health/readiness probe. The installer never activates the record or routes inference. Activation, Adapter health/readiness and real model-backed inference remain separate, unvalidated lifecycle gates. The SHA-256 values are compared to PyPI release metadata; this does not assert publisher identity or signed-candidate binding.

Developer-reported local validation on source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`: 153 focused Backend tests, targeted Ruff, compileall, root diff/show checks and clean Working Tree; 121 focused Flutter tests and targeted analyzer with info-only diagnostics. See `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 — POSIX package-tree durability before registry publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

For a newly extracted package, the installer now re-walks the private staging tree without following links. On POSIX it requires regular single-link files and real directories, fsyncs every regular file, and fsyncs directories from leaves to root before publication. After the staging-to-final atomic rename, it fsyncs both the staging parent and managed runtime root before writing the registry.

If either parent-directory fsync fails after rename, the installer raises `runtime_package_publication_sync_failed` and preserves the final package directory plus its ownership marker. It does not eagerly remove a directory whose rename may already be durable; the next explicit install uses the existing bounded marker-to-registry reconciliation. A staging-tree flush failure occurs before publication and follows normal owned-staging cleanup.

Windows behavior is unchanged; this slice makes no Windows package-tree or directory-durability claim. The change also does not establish universal power-loss guarantees or protect against non-cooperating external writers. Source: `7d559b985166fe12a65114da5237715f16f7019c`; regressions: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`. Developer-reported focused local macOS validation passed: **62 pytest tests and 11 subtests** across the installer, registry and activation suites; targeted compileall, targeted Ruff (`All checks passed!`) and `git diff --check` also passed. This newer run supersedes the earlier 59-test result for this combined scope and includes the package-tree durability regressions in the installer suite. Exact commands/evidence are in `docs/history/VALIDATION_LOG.md`. This does not establish Windows package-tree durability, universal power-loss guarantees or Windows acceptance. Decision: ADR-103.

---

## Batch 06 — POSIX registry directory durability and ambiguous commit handling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Registry publication writes and fsyncs a private temporary file, atomically replaces `managed-runtimes.json`, then fsyncs the application-state root directory on POSIX before returning success. If the directory fsync fails after replacement, the registry attempts to restore the exact previous bytes (or remove a newly created registry) and sync the directory again. It refuses to overwrite a registry whose visible bytes no longer match the payload it just published. If restoration cannot be confirmed, it raises `runtime_registry_commit_recovery_failed`.

The installer must preserve renamed package directories and their private publication markers on that recovery error; final exception classification is in commit `ab29cc14791c073617476d9deff8ee6ff9a9652b`. The next explicit install performs the existing bounded marker-to-registry reconciliation. This closes the unsafe eager-cleanup path for an ambiguous registry publication, but does not prove package-tree power-loss durability, arbitrary external-writer safety, Windows durability, or universal filesystem behavior. Focused local validation is pending; exact commands are in `docs/history/VALIDATION_LOG.md`.

---

## Focused validation update — installer transaction serialization (2026-11-21)

The installer/activation publication lock implementation has passed its focused local validation: **73 tests and 11 subtests**, targeted Python compileall, and targeted Ruff (All checks passed!). The abandoned-staging recovery implementation and regressions have focused local validation PASS. Final-directory/registry crash reconciliation is source-committed and its local validation is pending. See docs/history/VALIDATION_LOG.md.

# UMRMP Batch 05 — Runtime Package Acquisition & Installation Contract

**Status:** Source implemented on `main`; focused installer/activation lock validation PASS. Production acquisition remains fail-closed until the release-owned trust configuration and existing replay checkpoint are provisioned.

## Scope

Batch 05 owns the transition from a fresh, candidate-bound approval to an installed but inactive runtime dependency closure:

1. resumable HTTPS artifact download;
2. exact artifact byte-count and SHA-256 verification;
3. secure ZIP / TAR.GZ extraction;
4. dependency-first package installation;
5. atomic publication of inactive `ManagedRuntimeRegistry` records.

Batch 05 does not select or activate a runtime, execute an installed binary, perform health checks, change inference routing, or roll back an active runtime. Those are later lifecycle responsibilities.

## Approval and trust boundary

- The Desktop still submits only the server-issued review ID, decision and strict update-approval flag. It never submits URLs, digests, package sizes, paths, target metadata or executable information.
- An Approve decision is persisted first, then the Backend re-fetches and verifies the signed Manifest v2 using the release-owned trust store and the already-provisioned replay checkpoint.
- The exact manifest sequence/digest, candidate fingerprint, runtime ID/version and target must match the persisted approval. The active installed-version baseline must also remain unchanged.
- The decision store atomically consumes the approval once. Expired, declined, deferred, consumed, changed or unavailable approvals fail closed before artifact download.
- A consumed approval is not restored after an installation failure. The user must review and approve the current candidate again. Candidate-pinned partial bytes may be resumed only when runtime ID/version/release ID, full target, URL, declared size and SHA-256 match the sidecar.
- The checked-in acquisition configuration remains empty and replay state is not provisioned by this feature. Therefore ordinary packaged builds continue to fail closed until release engineering supplies reviewed trust configuration and the canonical checkpoint.

## Resumable downloader

Implementation: `backend/agent/inference/runtime_v2_downloader.py`.

- HTTPS only; exact allowlisted host; credentials, fragments, nonstandard ports and redirects are rejected.
- Uses exact HTTP Range requests for partial bytes and validates the complete `Content-Range` tuple and declared remaining length.
- If the origin ignores Range and returns a full 200 response, the partial is truncated and the transfer restarts; bytes are never appended to a full response.
- Partial metadata is private and binds schema version, runtime ID/version/release ID, full target, exact URL, expected byte count and expected SHA-256. A mismatched or unowned partial is rejected.
- Transport interruption and cooperative cancellation preserve partial bytes. A complete partial left by process interruption is re-hashed and atomically published without another network request.
- The downloader verifies exact size and SHA-256 before atomic publication. The installer independently repeats size/hash verification before extraction.
- Redirects are not followed and no bearer credentials are sent to artifact hosts.

## Secure extraction and resource bounds

The v2 extraction implementation is shared with `RuntimeManifestV2UpdateCoordinator` and used by the install-only coordinator:

- Only signed `zip` and `tar.gz` formats are accepted.
- Absolute paths, traversal, backslashes, NULs, symlinks, hardlinks, devices, FIFOs, encrypted ZIP entries and unsupported special entries are rejected.
- Entry count, per-entry size, cumulative unpacked size and total dependency-closure size are bounded by the signed package/resource declarations and local ceilings.
- Files are created exclusively in a private staging directory; duplicate file paths and overwrite attempts fail.
- The declared entrypoint must exist inside the extracted package. It is not executed in Batch 05.

## Cross-process install and publication serialization (FOCUSED LOCAL VALIDATION PASS)

- `.managed-runtime-install.lock` serializes cooperating installer instances for the same application state root across the complete explicit install lifecycle, including download and staging. It rejects same-thread recursive installation attempts. This protects the shared candidate-bound archive and sidecar paths from concurrent installer mutation.
- The installer acquires `.managed-runtime.lock` only for final immutable version-directory publication and the matching `ManagedRuntimeRegistry.register_many` transaction. Activation, rollback, recovery and other registry mutations use this same transaction lock; they are not blocked by the install's network/download phase. User-supplied progress/checkpoint callbacks are not invoked while this transaction lock is held.
- Lock ordering is install lock, then runtime transaction lock. The transaction lock is held through rollback cleanup if final publication fails, preventing a cooperating registry writer from registering a path while the installer removes it.
- Both locks are advisory and serialize only cooperating MYAGENT processes. They do not protect against external writers or establish crash recovery for in-flight staging/commit.
### Abandoned extraction staging recovery (FOCUSED LOCAL VALIDATION PASS)

- While holding `.managed-runtime-install.lock`, the installer first creates and fsyncs an exclusive adjacent `.owner` sidecar for a cryptographically unique staging name, then creates the staging directory. This closes the process-crash interval between directory creation and ownership marking: a crash before directory creation leaves a recoverable marker-only claim; a crash afterward leaves a marked directory.
- Recovery scans only direct children of the private `.staging` root (bounded to 8,192 entries). It removes a marked directory only when its sidecar is a regular, single-link file with the exact marker byte length and content; a valid marker with no corresponding directory is removed as an abandoned pre-creation claim. Unmarked directories, malformed/unknown markers, symlinks and unrelated entries are preserved. Normal completion and handled failures remove the operation's owned staging directory and marker.
- This recovers abandoned marked extraction trees on the next explicit install. The distinct crash interval after a staged directory has been renamed to its immutable final path but before the registry transaction commits is handled by the following interrupted final-directory publication reconciliation section.
- Developer-reported focused local validation passed for the subsequent preclaimed-staging recovery revision: **96 pytest tests + 15 subtests**, targeted compileall completed without errors and targeted Ruff returned `All checks passed!`. Exact commands: docs/history/VALIDATION_LOG.md.

### Interrupted final-directory publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- Before a newly extracted package directory is renamed from staging to its immutable final path, the installer writes a private package-local ownership marker containing the canonical inactive RuntimeRecord identity.
- On the next explicit install, after acquiring .managed-runtime-install.lock and then .managed-runtime.lock, recovery inspects at most 8,192 direct-child entries under the managed runtime root and accepts only regular, single-link marker files no larger than 4 KiB with the exact supported prefix and canonical record payload.
- If the registry contains the exact identity and all immutable record fields match (the active flag and installed_at metadata may have changed after publication), the directory is retained and the stale marker is removed. If neither the identity nor the package path is referenced by the registry, the owned directory is removed as an interrupted pre-publication orphan.
- A registry identity/path conflict fails closed and preserves the directory. Unknown/malformed markers, symlinks, and unmarked entries are preserved. Marker removal after registry publication is best-effort; the next explicit install can finish it.
- This is explicit-install process-crash reconciliation only. It does not add a startup sweep, protect external writers, or establish power-loss durability. The separate staging ownership claim is created before its directory to avoid an unmarked directory-creation crash interval.
- Developer-reported focused installer/registry/activation validation passed: **92 pytest tests + 15 subtests**, targeted compileall and Ruff. This validates the listed regression suite only; it does not establish packaged acceptance or general power-loss durability. Exact commands: docs/history/VALIDATION_LOG.md.

## Managed installation and dependencies

Implementation: `backend/agent/inference/runtime_manifest_v2_installer.py`.

- Re-resolves the candidate against the exact trusted manifest and requires complete candidate equality before installation.
- Installs the resolver's required dependency closure in dependency-first order. Optional dependencies are not installed.
- Artifacts are downloaded into a private app-state cache; version directories are immutable and derived from target, runtime ID/version, release ID and artifact digest.
- Existing version directories are reused only when their complete file-tree content matches the freshly extracted candidate.
- All new version directories are staged and moved into place before one atomic `ManagedRuntimeRegistry.register_many` write publishes the complete inactive dependency closure.
- If staging, directory commit or registry publication fails, newly committed unregistered directories are removed. The previous active inventory is not modified.
- Registry records retain package digest, manifest sequence/digest, candidate fingerprint, exact target and safe managed-root-relative paths. Every new record is inactive.

## API behavior

The authenticated decision endpoint remains:

`POST /api/v1/native-inference/runtime-consent/decisions`

- `decline` and `defer` return without download or install side effects.
- A valid `approve` is followed automatically by fresh trust/candidate verification, one-time approval consumption and Batch 05 installation.
- `status=installed` is returned only after every package in the required closure is digest-verified, extracted and atomically registered.
- The response reports installed package IDs/versions, `download_started=true`, `install_started=true` and `activation_started=false`.
- Installation failure after approval consumption returns a stable unavailable response. A new review/approval is required; resumable partial bytes remain candidate-bound.
- Desktop waits for the bounded install request and reports that the runtime remains inactive pending the separate activation step.

## Explicit non-goals and gates

- No active pointer is written and no record is marked active.
- No executable is launched; no health-check policy is implied by entrypoint presence.
- No model is loaded and no inference capability is enabled.
- No automatic startup acquisition is introduced.
- Cross-process installer serialization is implemented with `.managed-runtime-install.lock` under the existing application state root. It serializes cooperating installer lifecycles across download, extraction and commit so the shared candidate-bound resumable archive/sidecar paths cannot be concurrently mutated by another MYAGENT installer. During final version-directory publication and the atomic registry update, the installer additionally holds `.managed-runtime.lock`, the same transaction lock used by activation and registry mutations. The activation transaction lock is not held during network download or extraction. Both locks are advisory; external writers that bypass MYAGENT remain outside the guarantee. Marked abandoned extraction staging directories are recovered on the next explicit install as described above. Crash recovery after final-directory rename but before registry commit remains a separate reconciliation path; power-loss durability and arbitrary external writers remain outside the guarantee. Partial artifact transfer remains resumable on a later explicit approval.
- Release trust provisioning, replay-checkpoint lifecycle, local validation, packaged macOS/Windows acquisition and Batch 06 activation/health-check/rollback remain separate gates.


## VG-01 — Signed Python wheelhouse package contract and managed installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runtime Manifest v2 package may now carry an optional `python_environment` object. This is a signed part of the package contract and candidate identity; it is not a separate trust or installation channel.

- The object pins `implementation=cpython`, the exact Python major/minor version, safe relative `wheelhouse_path` and `venv_path`, a signed `max_installed_bytes` ceiling, and 1–128 exact wheel records.
- Each wheel record binds the canonical distribution project name, exact installed version, wheel filename, SHA-256 and byte size. The manifest-draft builder, candidate review and installer parse each wheel filename and require its embedded project/version and PEP 425 tags to match the declared CPython host before the wheel is accepted; the installer rechecks this before opening the file with no-follow semantics and hashing it. Duplicate projects/filenames, the pip bootstrap distribution, unsafe paths/names, invalid digests and a wheel larger than 2 GiB or wheelhouse totals above 6 GiB are rejected. The managed environment has a signed 8 GiB maximum installed-size ceiling.
- The package entrypoint must be the platform-specific Python executable inside the declared venv and use the existing `platform_launcher` entrypoint kind. Python minor version is an independent compatibility dimension; it is not folded into `PlatformTarget.abi`.
- The contract also requires the aggregate wheel bytes not to exceed the archive's expanded size and the archive-expanded bytes plus the signed installed-size ceiling to remain within the 16 GiB total bound. The catalog candidate fingerprint binds every Python environment field and every wheel identity/digest/size. Changing any wheel or interpreter detail changes the candidate identity and invalidates stale review/approval.
- The existing signed archive is downloaded and verified through Manifest v2, then extracted into private installer staging. The installer permits the Python environment only on the root Runtime package, rechecks each wheel's regular-file type, link count, size and SHA-256, and creates a fresh managed venv with `venv --copies`.
- Pip receives only the explicit verified wheel paths with `--no-index --no-deps --only-binary=:all:`; network index access and implicit dependency resolution are disabled. `pip check` and exact installed distribution-version checks must pass before publication. The complete installed venv is bounded by the signed size limit and a 200,000-entry ceiling.
- Installation continues through the existing private staging, package-tree durability, atomic publication marker, Registry transaction and crash-recovery lifecycle. The Runtime remains inactive; activation and release-owned health/capability probes remain separate.
- The current subprocess process-tree guard is POSIX-only. The catalog rejects Python-wheelhouse candidates for Windows with `runtime_python_environment_host_unsupported` until a Windows-safe process-tree cancellation implementation is admitted. Darwin and Linux remain subject to exact CPython and wheel-tag compatibility.

This slice does not fetch wheels from PyPI or perform dependency resolution. Release owners must supply the complete wheelhouse inside the signed Runtime archive. It does not alter the developer's active project `.venv`. Developer-local validation on macOS 27.2.1 / arm64 / CPython 3.14.6 passed 70 focused unittests, targeted Ruff, targeted compileall and repository-root diff-check. This is source validation only; no actual wheelhouse installation, activation, readiness or model inference is claimed.


## VG-01 — Diffusers official PyPI macOS wheelhouse installation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Diffusers now supports two acquisition sources within the existing Runtime consent and installer lifecycle. The signed Runtime Manifest v2 path remains available for release-owned packages, including the Linux x86_64/CUDA target. Apple Silicon macOS also has a Direct Upstream PyPI path for a pinned CPython wheelhouse; this is not a parallel installer or consent system.

- The direct PyPI target is restricted to `darwin/arm64/cpu/macos-arm64`, macOS 15+, positive Metal capability detection and CPython 3.11–3.14. Intel macOS, macOS CPU fallback and non-Metal hosts are rejected.
- The pinned root distributions are `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1` and `accelerate==1.16.0`. Backend resolves the complete active PEP 508 dependency closure from official PyPI JSON and PEP 691 Simple API metadata, evaluates markers for the actual target, and accepts only compatible binary wheels. The bounded closure is at most 128 wheels / 1 GiB aggregate / 256 MiB per wheel.
- PyPI `info.requires_python` and per-file `requires_python` values that are empty strings are normalized to no declared Python constraint, matching the upstream metadata semantics. Non-empty values remain bounded and parsed as PEP 440 specifiers; malformed values still fail closed.
- Desktop reviews the exact versions, target, package count, total bytes and per-wheel SHA-256 metadata. Selecting Install is the explicit one-time consent. Backend re-resolves the same candidate, consumes the approval once, downloads only from `files.pythonhosted.org`, verifies every byte against the corresponding PyPI release metadata, and records download progress/cancellation. A changed candidate requires a new review.
- PyPI digest matching proves byte consistency with PyPI metadata only. It does not authenticate the publisher. In particular, missing PyPI provenance for Torch must remain visible; `publisher_identity_verified=false` and `signed_candidate_bound=false` are retained. The app must not describe this path as signed or publisher-authenticated.
- The installer rechecks every wheel digest and candidate fingerprint, creates a private CPython venv, and installs only explicit wheel paths offline with `--no-index --no-deps --only-binary=:all:`. It runs `pip check`, exact installed-version checks, imports the Diffusers/CogVideoX pipeline, and checks PyTorch MPS availability before atomic publication.
- Publication uses the existing managed install lock, private staging, publication marker/recovery, atomic rename and Registry transaction. The resulting `diffusers` record retains all four root versions, PyPI source and wheelhouse fingerprint, and is inactive. Activation, model compatibility, adapter readiness and inference remain separate gates.
- The installer does not download model weights or perform video inference. The existing CogVideoX adapter remains Linux x86_64/CUDA only; installing the Python engine on macOS does not enable MPS video generation.

The signed Manifest v2 route remains the higher-assurance option when a release-owned signed package and trust configuration are provisioned. Direct PyPI installation is an explicit user-approved, metadata-digest-verified package installation path, not a replacement for signed release provenance.


## VG-01 — Diffusers macOS arm64 / CPython 3.14 release audit checkpoint (2026-11-30)

The current upstream root candidate set is documented in `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`: torch 2.15.0, diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0, and conditional torchvision 0.29.2. These are root candidates only. This contract does not admit a release until the complete target-specific transitive closure has been resolved and represented by exact wheel filenames, tags, sizes, SHA-256 values and dependency metadata.

For the signed Manifest v2 route, the release builder must run on the target macOS arm64 CPython 3.14 host because the manifest-draft tool validates wheel tags against the builder interpreter's `sys_tags()`. Build only binary wheels; reject sdists, unresolved dependencies and incompatible tags. Independently audit native libraries, licenses, SBOM, source/provenance and resource ceilings. The signed installer remains offline-only and consumes the signed wheelhouse. The separate bounded Direct Upstream PyPI resolver/download path for macOS is documented above.

The PyPI release files for torch 2.15.0, torchvision 0.29.2 and accelerate 1.16.0 currently lack PyPI provenance. A matching PyPI SHA-256 is byte-integrity evidence against metadata, not publisher authentication. This must remain explicit in the signed release review. The checked-in runtime acquisition config remains empty until the release owner supplies reviewed public trust configuration, approved endpoint/host allowlists and the existing replay checkpoint. The private Ed25519 key must remain outside the repository.


## Diffusers macOS arm64 / CPython 3.14 target-host wheelhouse build

The release-builder entrypoint is `backend/scripts/prepare_diffusers_macos_wheelhouse.py`. It resolves the pinned Diffusers/PyTorch/Transformers/Accelerate roots on the actual macOS arm64 CPython 3.14.6+ host, selects binary wheels only, verifies the downloaded files against the pip resolver report, and can perform a disposable offline venv install plus `pip check` and CogVideoX/MPS import smoke only when the explicit `--run-offline-install-smoke` flag is supplied after supply-chain review; wheel execution is disabled by default. This smoke does not run generation or validate the still-open video-export dependency. The optional audited torchvision root is opt-in and must not be added without pipeline evidence.

This tool emits an unsigned deterministic wheelhouse archive, exact requirements lock with hashes, resolver report and audit JSON. Its output is explicitly metadata-trust-only and non-installable. It does not publish to the application, create a signed candidate, sign a manifest, configure trust/replay state, perform native dylib or SBOM/license review, or enable inference. Release admission continues through the existing Runtime Manifest v2, explicit consent, host revalidation and offline managed installer. The Registry remains inactive after installation.

Local target-host execution and focused test validation are pending; no artifact or install PASS is claimed.


### Diffusers SPDX dependency-graph audit follow-up (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The target-host audit now emits SPDX `DEPENDS_ON` relationships derived from the pip resolver's `Requires-Dist` metadata. PEP 508 environment markers are evaluated on the target macOS host, requested extras are propagated transitively, and unresolved active dependencies, incompatible versions, orphan wheels and direct-URL dependencies fail the audit. The builder's dependency metadata is cross-checked against the pip resolver report before SBOM generation.

This is SBOM traceability and closure-validation hardening only. It does not clear the outstanding native, license, provenance or release-owner review gates, and does not create a signed or installable candidate. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.


## Diffusers wheelhouse audit host binding

The target-host audit tool must execute on the same macOS arm64 / CPython 3.14 host used for wheel resolution. It compares the builder's recorded target against the actual audit process OS, architecture, CPython implementation, full Python version and macOS version before evaluating the wheel inventory. This ensures that `sys_tags()` and PEP 508 environment markers are evaluated against the target interpreter rather than a caller-supplied target declaration. A mismatch is a hard audit failure. The generated supply-chain report records the verified target tuple.

This is a host/marker correctness check only. It does not verify upstream publisher identity, resolve native dependency portability by itself, approve licenses, or admit/sign the candidate.

## Diffusers CPython wheelhouse installation smoke gate

For a signed Runtime Manifest v2 candidate whose root package has runtime_id=diffusers and a signed python_environment contract, the managed installer must complete the existing offline wheel verification, isolated venv creation, explicit-wheel installation, pip check and exact installed-version inventory, then run a bounded package smoke before the Runtime can be published to the inactive Registry:

- Import torch, diffusers, transformers, accelerate and CogVideoXPipeline without loading model weights or accessing the network.
- Require torch.backends.mps.is_available() on the admitted Apple Silicon macOS target, or torch.cuda.is_available() on the admitted Linux CUDA target.
- Exercise diffusers.utils.export_to_video with two synthetic frames; require a regular, single-link MP4 file between 16 bytes and 16 MiB with an ftyp signature. Remove the temporary artifact after inspection.
- Treat timeout, cancellation, import/accelerator failure, export failure or invalid output as installation failure; do not publish the candidate. The Runtime remains inactive after successful installation.

This gate does not download model weights, perform inference, prove model-specific memory requirements, replace signed health/capability probes, approve native dependencies/licenses/provenance, or authorize activation. The target-host wheelhouse build and signed release admission remain separate prerequisites.

## Diffusers standalone review resolution

The Diffusers engine-card review is a signed-catalog-only operation. `list_reviews_for_runtime("diffusers")` resolves the current trusted Runtime Manifest v2 catalog and returns only exact Diffusers reviews; it does not invoke the unrelated OpenVINO/MLX-LM PyPI resolvers or the llama.cpp GitHub release resolver. Missing/invalid signed release configuration or replay state yields no installable Diffusers review. This keeps the card's Review/Install action on the same signed candidate, one-time consent, fresh revalidation, downloader, offline wheelhouse installer and inactive Registry lifecycle described above.

The authenticated `POST /api/v1/native-inference/runtime-consent/review?runtime_id=diffusers` route dispatches to `list_reviews_for_runtime("diffusers")` when the provider supports runtime-scoped review. The provider resolves only the signed catalog and filters Diffusers candidates. This avoids running unrelated direct-upstream discovery during a Diffusers card review; approval and installation continue through the shared signed Manifest v2 lifecycle.

## 2026-11-30 — Direct PyPI pinned-root wheel selection

The direct Diffusers PyPI resolver must select root and transitive wheels with the same deterministic CPython/macOS arm64 compatibility-tag ordering. For every root release, it validates canonical distribution identity and the exact pinned version parsed from the wheel filename, rejects yanked/non-wheel artifacts, applies the file-level (or release-level fallback) `Requires-Python`, and chooses exactly one best-ranked compatible wheel. A missing match or a tie at the best compatibility rank fails closed. Root selection must not depend on a per-project filename regex or a stale literal version embedded in a pattern.

Regression coverage belongs with `backend/tests/test_diffusers_runtime_installation.py`; local validation evidence is tracked separately in `docs/history/VALIDATION_LOG.md`.


## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.

## Diffusers offline release bundle installation — Batch 3

The managed installer now exposes `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`. It accepts only the dedicated offline candidate plus the transferred archive path; it re-verifies the archive/candidate, checks the exact macOS arm64 / Metal / CPython 3.14 target, and uses the existing install lock, owned private staging, publication marker, atomic directory rename, Registry transaction and crash-recovery semantics.

Before extracting wheel payloads, it requires a successful macOS Seatbelt preflight. All venv creation, pip installation, `pip check` and import/MPS probes run through the dedicated offline sandbox runner. The profile denies network operations, restricts reads to system/Python/staging roots, and limits writes to the private staging tree. Pip is given only the exact verified wheel paths with `--no-index --no-deps`; no resolver, PyPI acquisition or network fallback is used. Cancellation and timeout terminate the sandbox process group. The final Runtime record is inactive and uses the distinct `source_kind=offline_bundle`, persisting bundle fingerprint, archive SHA-256/size and Python version; it is not mislabeled as PyPI provenance.

This implementation is source/test committed but local validation is pending. The known target-host `sandbox-exec` SIGABRT means real installation is still blocked until the sandbox preflight succeeds on the target Mac. Publisher identity, signature and human security review remain separate evidence; successful package installation would not establish those properties or prove model inference.


## Diffusers offline installer isolation gate — 2026-12-01

The offline-bundle managed-installer path requires successful preflight of the exact deny-by-default, network-denying Seatbelt policy before extraction or package-controlled execution. On the target macOS host, preflight currently fails with `SIGABRT` (return code `-6`); the installer must therefore remain fail-closed. Developer-reported focused regression validation is 77 passed (2 warnings; 15 subtests), with targeted Ruff, compileall and diff-check passing. This is source/test validation only, not evidence of a real install or Runtime activation. No unsandboxed fallback is allowed.


## Diffusers offline install cancellation regression — 2026-12-01

Added a managed-installer regression that starts from an existing active offline-bundle Runtime, cancels at the first staging checkpoint, and verifies: no sandbox preflight or payload subprocess is launched; the active Registry record is unchanged; and the owned staging directory is empty after failure. Test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

Local execution of this new regression is pending. The earlier 77-test developer report does not cover it. The target-host Seatbelt preflight remains a hard blocker (`SIGABRT`, `-6`); no unsandboxed execution is permitted.


## Diffusers offline install cancellation regression — 2026-12-01

Added a managed-installer regression that starts from an existing active offline-bundle Runtime, cancels at the first staging checkpoint, and verifies: no sandbox preflight or payload subprocess is launched; the active Registry record is unchanged; and the owned staging directory is empty after failure. Test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

Local execution of this new regression is pending. The earlier 77-test developer report does not cover it. The target-host Seatbelt preflight remains a hard blocker (`SIGABRT`, `-6`); no unsandboxed execution is permitted.


## Diffusers offline bundle Consent integration — Batch 3

The managed installer is now reachable through the existing Runtime Consent workflow using a dedicated offline_bundle source identity. The authenticated local review endpoint accepts a selected archive path and detached SHA-256; Backend copies the exact bytes into private digest-addressed app-state storage and verifies the source, archive member set, manifest, lock and wheel digests before review.

The durable Consent identity binds bundle fingerprint, archive SHA-256/size, target, CPython 3.14 and candidate fingerprint. PyPI, signed Manifest and upstream-release identities reject offline bundle provenance fields. The provider reconstructs the current review from the stored archive at decision time, then re-verifies the archive and installed-version baseline immediately before consuming the one-time approval. A changed or missing archive cannot reuse the approval.

After approval, the provider invokes the existing RuntimeManifestV2Installer.install_diffusers_offline_bundle method. The API validates the resulting inactive Registry record against the exact bundle provenance. Installation remains deny-network Seatbelt-only; no fallback is permitted. The review reports approval_ready=false and installable=false; approve is rejected until wheel security review and execution-isolation gates are satisfied. Integrity-only verification does not imply publisher identity, signature or security approval.

Local validation of the Consent/store/API changes is pending. The target-host Seatbelt preflight remains blocked with SIGABRT, so real installation and Runtime publication are not accepted. Desktop bundle selection remains Batch 4.

### Diffusers offline installer — sandbox executable boundary

The offline Seatbelt runner accepts only an absolute executable path resolving to the exact host `sys.executable` used for venv creation, or a regular executable whose lexical and resolved paths remain inside the private staging root. Staging interpreter symlinks, symlink escapes, relative/external executables and NUL-containing command arguments are rejected before preflight/process creation. The installer uses the host interpreter only for venv creation and the copied venv interpreter for pip and package probes. This is an application-level command allowlist layered on top of the OS deny-default/network-denying sandbox; it is not a substitute for a successful Seatbelt preflight.

The executable-boundary source and regression tests are committed; local validation is pending.


### Diffusers offline installer — macOS Seatbelt loader compatibility follow-up

A target-host diagnostic on macOS 27.2.1 / CPython 3.14.6 showed that /usr/bin/true aborts under the previous restricted-read profile but succeeds under a diagnostic profile with explicit system read roots and file-map-executable access. The production runner now incorporates the tested narrow system read roots and executable-mapping paths. It intentionally does not include the diagnostic's blanket (allow file-read* (subpath "/")) rule.

The policy continues to deny by default, deny all network operations, and permit writes only under the private staging root (plus /dev/null). The source/test change is committed, but local regression/static validation and the production preflight rerun are pending. A successful /usr/bin/true diagnostic is not evidence that host Python, the staging interpreter, pip, package imports or the real managed installation work.

### Diffusers offline installer — exact host Python metadata access

The macOS Seatbelt profile may grant `file-read-metadata` on the exact lexical and resolved host/base Python executable files needed by the trusted venv bootstrap. This is separate from directory-vnode metadata traversal for ancestor directories. It MUST NOT be broadened to a Homebrew installation subtree. Network access remains denied and writes remain confined to private staging. The target-host integration test must pass before this isolation boundary is considered available.



### Diffusers offline installer — exact sysconfig base-interpreter alias

When CPython's `sysconfig.BINDIR / basename(sys._base_executable)` produces an executable path whose strict resolved target exactly equals the verified `sys._base_executable`, the macOS Seatbelt profile may grant literal access to that one configured alias. Its parent directories may receive metadata-only traversal permission. This supports CPython venv bootstrap on layouts such as Homebrew `opt/bin` symlinks without granting read access to a Homebrew subtree. If the alias does not resolve to the verified base executable, it is not admitted. Network remains denied and writes remain confined to private staging.


## 2026-12-02 — Bundled CPython packaging source slice (LOCAL BUILD NOT VALIDATED)

`backend/scripts/package_macos_backend.sh` now pins the previously developer-verified PBS 20261124 CPython 3.14.10 ARM64 `install_only` asset by exact asset ID, byte size and SHA-256; downloads only over HTTPS, verifies size/digest before extraction, validates the tar member table, relative symlink containment and target existence, rejects duplicate paths/hardlinks/special files/path traversal, extracts into fresh private staging with a single bounded tar reader, retains the runtime's license/notice tree, writes immutable asset provenance, and stages the runtime at `Contents/Resources/managed-cpython` and preserves extracted executable permission bits. This is a packaging-source implementation slice only. The XPC service/worker, signing, Backend isolation bridge, and actual macOS build/extraction validation are still pending. Do not treat this runtime as executable by the installer until the signed XPC boundary is implemented and verified.


## 2026-12-03 — Worker execution request sequencing (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The native XPC Service exposes a bounded Worker command method using the existing exact v1 request envelope. Each command is bound to the verified install-stage owner marker by request ID, stage ID, bundle fingerprint and timeout. `create_environment` and `validate_environment` require an empty wheel list; `install_wheels` must reproduce the exact staged wheel descriptor inventory.

The Service-owned workspace records a durable single-byte state file with mode 0600, opened descriptor-relatively without following symlinks. The only accepted successful transitions are prepared → create in-progress → created → install in-progress → installed → validate in-progress → validated. A failed command records a terminal failure state; an interrupted in-progress state is not replayed. Discard refuses to remove a workspace while a command is in progress. State changes are fsynced.

The Service launches only the embedded signed Worker at its fixed bundle path, with fixed argv, private workspace cwd, minimal fixed environment (including the Service sandbox `TMPDIR`) and bounded stdin/stdout. Worker responses are strict-schema decoded and bound to the request ID and command.

**Fail-closed gate:** XPC execution remains disabled by a Service-side constant (`workerExecutionEnabled = false`), and the advertised `execution_enabled` capability remains false. This implementation does not authorize or perform package execution, output transfer, Runtime publication or activation. Target-Mac Xcode/XCTest and effective sandbox/network-confinement validation are pending for this revision.


## 2026-12-06 — Seatbelt runner focused macOS validation update

The preflight diagnostic path now captures at most 8 KiB of `sandbox-exec` stderr and retains the existing stable failure code, return code and signal name. Developer-reported Apple Silicon macOS / CPython 3.14 validation:
- `python -m pytest tests/test_diffusers_offline_sandbox.py -q`: **17 passed**. This includes the target-host smoke that creates a private venv without pip and executes the staged Python through the production Seatbelt runner.
- `python -m pytest tests/test_diffusers_offline_runtime_installer.py -q`: **18 passed**. This is focused regression coverage; package/Worker execution in the installer transaction test is mocked.

Each command emitted one non-failing AnyIO `PytestRemovedIn10Warning`. The narrow Seatbelt host/staging-Python smoke is now validated on the target Mac, superseding the earlier `SIGABRT (-6)` status for that smoke only. No real wheel install, pip execution, network-attempt denial, Managed CPython/XPC execution, Runtime Output handoff, Registry activation or MPS inference is claimed. Keep security review and publisher/signature consent gates closed. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Backend XPC stage adapter focused unittest validation

Developer-reported Apple Silicon macOS / CPython 3.14 result from `backend/`: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v` — **21 tests passed** in 7.594s (`OK`), no warnings. The suite exercises Backend-side wheel transfer, exact wheel identity/drift checks, fixed Worker command sequence, capability-probe validation, cancellation and cleanup, and Runtime Output stream integrity/path validation.

This validates the Backend adapter's focused unittest contract, not the live signed XPC Service/Worker path. No actual package installation, pip network-denial attempt, Runtime publication/Registry activation, Diffusers/Torch import or MPS inference is claimed. Preserve the existing fail-closed execution and security-review gates. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-07 — Direct PyPI Diffusers uses local Backend execution

The primary macOS Direct Upstream PyPI Diffusers route no longer dispatches package commands through OfflineRuntimeService, OfflineRuntimeWorker, OfflineRuntimeClient or the Runner XPC relay. After the exact one-time consent is consumed, Backend downloads the reviewed wheel closure from files.pythonhosted.org, validates each file's size and SHA-256 against the current PyPI release metadata, and calls RuntimeManifestV2Installer.install_diffusers_wheelhouse().

That installer creates the managed venv with the running Backend interpreter (sys.executable), installs only the verified local wheel paths using --no-index --no-deps --only-binary=:all:, runs pip check, verifies exact installed distribution versions and imports Diffusers/PyTorch/Transformers/Accelerate plus the CogVideoX pipeline and MPS capability. It then uses the existing private staging, publication marker, atomic directory rename and Registry transaction to publish an inactive Runtime record. Activation remains separate.

This route explicitly does not receive the XPC Worker's App Sandbox inheritance or network-denial guarantees. The local Backend is the execution authority for this approved package operation. Existing cancellation, timeout, exact wheel digest, private staging, symlink/path checks, output-size/resource bounds and atomic publication protections remain. The offline ZIP-bundle source strategy is separate and is not redefined by this Direct PyPI change. PyPI metadata digests remain byte-consistency evidence, not publisher authentication.

Local Backend tests/Ruff/compileall, Flutter format/tests/analyzer and a real macOS Diffusers installation are pending; no installation PASS is claimed.

