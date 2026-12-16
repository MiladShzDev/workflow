## 2026-11-29 — Independent source audit records recursive submodule evidence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The independent llama.cpp archive audit now emits schema version 2 and records the exact output of `git submodule status --recursive` in `source.submodule_status`. It continues to reject uninitialized, mismatched or conflicted submodule states before inspecting the archive. This makes the independent audit report directly comparable with the builder's captured source state; it does not assert source-to-binary linkage. Regression tests cover the recorded status and rejection of an uninitialized submodule. Local tests, Ruff, compileall and diff-check are pending.

The native macOS runbook's malformed escaped code fences and shell line continuations were corrected and its duplicated macOS/Windows section numbering removed. See [Runtime Release Runbook](RUNTIME_RELEASE_RUNBOOK.md).

## 2026-11-29 — Automated macOS Mach-O dependency portability gate (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`backend/scripts/audit_llama_cpp_build.py` now has an opt-in `--macos-portability-audit` gate for native macOS TAR.GZ release candidates. It safely streams the already structurally-validated archive into a private temporary directory without extracting archive-controlled paths, identifies all Mach-O members, and inspects every executable/dylib with `/usr/bin/otool -L` and `otool -l`. Any dependency or `LC_RPATH` that points to `/opt/homebrew` or `/usr/local` rejects the audit. The report records each Mach-O path, linked dependencies and RPATHs. The mode is Darwin-only, requires the declared entrypoint itself to be Mach-O, and remains separate from source/artifact linkage, provenance, code-signature, trust and real inference evidence.

Focused regression coverage includes relocatable `@rpath`/ `@loader_path` references, a Homebrew OpenSSL dependency, and a machine-local `/usr/local` RPATH. Local unittest, Ruff, compileall and diff-check are pending; no PASS is claimed. Exact command and result must be added to `docs/history/VALIDATION_LOG.md` after developer-local execution.

## 2026-10-25 — v2 trusted-manifest install lifecycle primitive added (VALIDATION PENDING; NOT ENABLED)

Added `runtime_manifest_v2_update.py` and focused tests. The coordinator accepts only `TrustedRuntimeManifestV2`, resolves the required dependency closure, requests consent bound to manifest sequence/digest plus every package identity, re-verifies the manifest after consent, and rejects any closure fingerprint change. It downloads and SHA-256/size-verifies the full closure before installation writes; extracts ZIP or TAR.GZ entries with path/type/count/size limits; health-checks each entrypoint; commits immutable package directories; and atomically replaces one `active-runtime.json` pointer only after the complete closure passes. Failure before pointer replacement leaves the prior active pointer unchanged and removes newly committed unactivated directories.

This is an injectable lifecycle primitive, not yet a production API/app wiring. No trust root, manifest URL, download implementation, OS-specific health probe, disk-space reservation, or app bundle configuration is invented. `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}`; runtime acquisition stays disabled until release-owned trust config, caller integration, rollback/package E2E and platform validation are proven. Tests have not been run locally; phase remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Pure v2 dependency-closure planner added (VALIDATION PENDING)

Added `runtime_manifest_v2_dependencies.py`, a side-effect-free resolver that produces a deterministic dependency-first closure for a requested runtime and exact target. Required dependencies are matched by exact runtime ID/version/target; missing dependencies, version mismatches, ambiguous roots, duplicate package identities and cycles fail closed. Optional dependencies are excluded. Six unit tests were added. This is planning logic only: it does not download, stage, install, activate, or connect the v2 contract to the installer. Local tests were not run in this environment. Runtime acquisition remains disabled; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Existing runtime tree integrity — 2026-10-24

`RuntimeUpdateCoordinator` now includes directory entries (including empty directories) in the existing-version tree comparison, alongside regular-file SHA-256 digests. This prevents an installed version with extra empty directories from being treated as byte-tree-equivalent to the verified archive. Regression coverage was added for an unexpected empty directory. Source and test changes are committed on `main`; local validation is pending. This does not wire the coordinator into runtime acquisition or unblock release trust configuration.

## 2026-10-24 — Bounded macOS bundle-resource handoff (SOURCE ADDED; VALIDATION PENDING)

`AppDelegate.swift` now asks `RuntimeAcquisitionConfigResource` to read `runtime-acquisition-config.json` from the signed app bundle and passes `MYAGENT_RUNTIME_ACQUISITION_CONFIG` only when the reader accepts a non-symlink regular file of at most 64 KiB containing strict UTF-8, non-empty JSON object data. Missing/invalid resources leave the environment variable unset; the launcher does not inherit a caller-supplied value. The Xcode project includes both the reader source and resource. The checked-in resource is deliberately `{}`, rejected by the reader, so this revision does not contain or imply production trust values.

Seven XCTest cases were added for missing, valid, symlink, directory, oversized, invalid UTF-8, malformed JSON and empty-object inputs. They have **not** been run here. macOS build/test, packaged app inspection, backend config tests, and release replacement with reviewed trust configuration remain pending. Runtime acquisition remains unavailable until those checks and replay-state provisioning are reviewed; no download, install, activation, model loading or generation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — ADR-060: release-owned acquisition configuration delivery (IMPLEMENTATION OPEN)

ADR-060 selects a release-owned public JSON resource named `runtime-acquisition-config.json` inside the signed macOS application bundle as the only source for `MYAGENT_RUNTIME_ACQUISITION_CONFIG`. The trusted platform launcher must validate that the resource is a regular non-symlink file, no larger than 64 KiB, and strict UTF-8 before passing its content to the backend. The backend remains responsible for schema and trust-policy validation. Missing, unreadable, oversized, malformed, or invalid configuration must leave catalog checks unavailable; never fall back to inherited environment or mutable user state.

This is a design decision, not implemented behavior. Current `AppDelegate.swift` still omits the variable and no reviewed release-owned resource or verified packaging inclusion rule exists. Do not add fabricated endpoint/key/trust-domain/replay values. No tests or packaged-app validation were run for this documentation update. Acquisition, install, activation, model loading and generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


The implementation status below supersedes this older design-only note. The launcher, Xcode resource inclusion, bounded reader, and tests have since been added; validation and real release trust configuration remain pending.
---

## 2026-10-23 — Packaged acquisition-config handoff gap

The macOS AppDelegate sets an explicit environment dictionary for the child backend containing PATH, HOME, TMPDIR, MYAGENT_APP_STATE_ROOT and MYAGENT_MANAGED_RUNTIME_ROOT. It does not provide MYAGENT_RUNTIME_ACQUISITION_CONFIG, while backend/api/native_inference.py requires that value before it can check a catalog. No reviewed release-owned configuration artifact or secure injection mechanism was established in the reviewed source. Consequently, the packaged catalog check is expected to fail closed as unconfigured until a release-controlled delivery mechanism is implemented. Do not inherit arbitrary user environment values, hardcode production keys/endpoints, or create fake release configuration. Keep acquisition disabled.

---

## 2026-10-23 — Source audit correction: macOS backend supervisor

A fresh review of main confirms a macOS backend supervisor/root handoff exists in desktop/lib/services/backend_supervisor.dart, desktop/lib/main.dart and desktop/macos/Runner/AppDelegate.swift. The delegate starts the packaged backend, resolves the per-user Application Support root, and passes MYAGENT_APP_STATE_ROOT / MYAGENT_MANAGED_RUNTIME_ROOT. This supersedes older audit statements that no backend process launcher exists in the repository. It does not prove packaged launch works: local Flutter tests, analyzer, packaged lifecycle checks and state-root failure tests remain pending. No Windows equivalent has been established. Runtime acquisition is still blocked by release-owned trust-root/endpoint configuration, replay checkpoint lifecycle, candidate-bound consent UI, and complete staging/health-check/activation/rollback integration. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---


## 2026-10-24 — Signed runtime review metadata contract (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The signed runtime package schema now accepts optional `license_id`, `source_url`, `provenance_url`, and `source_revision` fields. Source/provenance URLs must be HTTPS, contain no user-info or fragment, and use the default HTTPS port. These values are parsed from the already signature-verified payload and included in the backend's canonical candidate identity/fingerprint. The API flags `review_metadata_complete` only when all four fields are present. Legacy signed manifests remain parseable for discovery but their candidates are not ready for human approval review. Flutter displays the metadata or explicitly reports missing values.

This does not establish that a provided license or provenance claim is substantively correct; it only ensures those claims are present in signed release metadata and safely represented. Candidate-bound consent, trusted release configuration, replay-state ownership, downloader/updater orchestration and local validation remain outstanding. No tests were run by the assistant. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; CLEANED REVISION)

After duplicate-definition cleanup, the developer reports 19/19 focused trust tests and 78/78 tests across the seven runtime regression modules passing. This is local unit-test evidence only; it does not establish Desktop integration or production acquisition approval. Application-specific state-root composition, reviewed production trust/endpoint configuration, and candidate-identity-bound Desktop consent remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; RECHECK PENDING)

The developer reports 19/19 tests in `tests.test_runtime_manifest_trust` and 78/78 across the seven-module runtime regression suite. These were run before duplicate-definition cleanup in the owner module, so rerun the same commands against the cleaned revision. The lifecycle owner remains disconnected from startup. Application-specific state-root composition, reviewed production trust/endpoint configuration, and candidate-identity-bound Desktop consent remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner (VALIDATION PENDING)

Added an explicit lifecycle owner for the durable replay checkpoint. It uses a fixed path beneath the supplied application state root, provisions a private directory only on an explicit call, rejects unsafe directory conditions, and never silently initializes state while opening it. Four focused tests were added but have not been run. This is not wired into startup. Application-specific state-root composition, release trust/endpoint approval, and candidate-bound Desktop consent remain open.

---

## 2026-10-24 — Config-bound manifest transport (USER-REPORTED PASS; INTEGRATION GATES OPEN)

The developer reports 13/13 focused fetcher tests and 74/74 combined runtime regression tests passing after adding `RuntimeAcquisitionConfig.create_fetcher()` and `fetch_manifest()`. This is user-reported local evidence, not assistant-run validation; exact commands and scope are recorded in `docs/history/VALIDATION_LOG.md`. The results validate the named unit-test modules only. They do not approve production key/endpoint values or establish config provenance. Application-owned replay-state provisioning and candidate-bound desktop consent remain unimplemented. Keep acquisition disconnected from startup. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---


## 2026-10-24 — Runtime acquisition config validation (USER-REPORTED PASS; INTEGRATION GATES OPEN)

The developer reports 12/12 focused tests and 73/73 combined runtime regression tests passing after adding `RuntimeAcquisitionConfig`. Evidence and exact commands are recorded in `docs/history/VALIDATION_LOG.md`. This is user-reported local evidence, not an assistant-run test. Configuration validation still does not establish release provenance or authorize production values. No approved production trust-root/endpoint contract or application-owned replay-state provisioning lifecycle has been identified; candidate-bound desktop consent is also still missing. Keep acquisition disconnected from startup. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Release-owned acquisition config validation (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added `RuntimeAcquisitionConfig` beside the bounded manifest transport. Its strict schema requires a release endpoint, a non-empty duplicate-free host allowlist, and trust-store data accepted by `RuntimeManifestTrustStore`. It rejects unsupported schema versions, malformed/noncanonical host entries, endpoint-host mismatch, URL credentials, query/fragment, and nonstandard ports. Focused unit tests were added in `tests.test_runtime_manifest_fetcher`; they have not been run locally. This type does not provide production values, prove configuration provenance, provision replay state, fetch manifests, or wire acquisition into startup. Production trust-root/endpoint approval and application-owned replay-state lifecycle remain blocking gates.

---

## 2026-10-24 — Runtime acquisition gate review (USER-REPORTED TEST PASS; PRODUCTION ACQUISITION BLOCKED)

The developer reports 69/69 passing across the manifest fetcher, downloader, manifest loader, signatures, trust, updater and package suites; this is user-reported local evidence, not assistant-run validation. Review of current source boundaries confirms:
- `RuntimeManifestTrustStore.from_mapping()` validates supplied trust data, but no approved production trust-root artifact is established in the reviewed paths.
- `DurableManifestReplayStore.initialize()` provides explicit sequence-zero provisioning and refuses overwrite; `load()` fails closed if state is missing. No application lifecycle owner for provisioning this state was found.
- `RuntimeUpdateCoordinator.update()` calls a supplied consent callback before downloading, but that callback does not provide a user-facing desktop consent flow or prove the consent is bound to a displayed candidate identity.
- `RuntimeManifestFetcher` requires the endpoint and hostname allowlist from its caller; no reviewed release endpoint contract is established.

These are release/integration gates, not reasons to invent production configuration. Keep acquisition disconnected from startup until the trust-root artifact, endpoint/allowlist, replay-state lifecycle and candidate-bound consent UI are reviewed and tested. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/CURRENT_PHASE.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Bounded signed-manifest transport primitive (IMPLEMENTED; VALIDATION PENDING)

Added `backend/agent/inference/runtime_manifest_fetcher.py` as an isolated HTTPS transport primitive. It requires a caller-supplied host allowlist, rejects redirects and nonstandard ports, applies a 10-second default timeout and 3 MiB response cap, checks JSON content type, rejects duplicate JSON keys, and decodes a strict detached-signature response envelope into exact payload bytes. It does not establish trust; signature/freshness/replay/package policy remain with `TrustedRuntimePackageManifestLoader`.

The transport is not wired to application startup or production acquisition. The endpoint and allowlist must come from reviewed release configuration, not user-controlled input. Eight focused unit tests were authored in `backend/tests/test_runtime_manifest_fetcher.py`; they have **not** been run locally. Production trust key, release endpoint, durable replay-state provisioning and candidate-bound consent UI remain blocking gates.

---

> **Architecture update (2026-10-23):** This audit's earlier “baseline target policy” is superseded by ADR-058. The app installer should not bundle a guessed host-specific inference runtime. Instead, install the bootstrap/capability-detection/trust/consent components, detect the host after installation, select an exact compatible runtime from the trusted signed manifest, and download/install it only after explicit user approval. The OS/architecture matrix below remains a compatibility-planning aid, not a list of runtimes to embed in the installer.

# Runtime Packaging and Baseline Audit

**Date:** 2026-10-23  
**Status:** REPOSITORY AUDIT COMPLETE; BASELINE ARTIFACTS NOT YET SELECTED OR PACKAGED  
**Scope:** Native inference runtime delivery for Flutter Desktop + Backend.

## Findings from the current repository

| Area | Observed state | Consequence |
|---|---|---|
| Desktop target scaffold | `desktop/macos/` exists; the repository root of `desktop/` does not contain a `windows/` directory. | macOS is the only checked-in native desktop runner scaffold observed in this audit. Windows release packaging cannot be assumed to exist. |
| Desktop CI | `.github/workflows/desktop-ci.yml` runs on `macos-14` and executes `flutter pub get`, `flutter analyze`, and `flutter test`. | CI does not currently prove Windows packaging or runtime inclusion. |
| Desktop assets | `desktop/pubspec.yaml` declares only `assets/web_interaction/provider_catalog.json`; no llama.cpp executable/runtime asset is declared. | The Flutter asset bundle does not currently demonstrate inclusion of a native inference baseline. |
| Backend runtime resolution | `RuntimeRegistry` accepts only an explicitly configured absolute executable path and fails closed with `RUNTIME_NOT_INSTALLED` when none is configured. | Runtime discovery/activation from an app-managed install location is not implemented. |
| Package metadata | `RuntimePackageManifest` models `runtime_id`, version, OS, architecture, HTTPS URL, SHA-256, size and optional minimum app version. Its current target identity does not include accelerator/backend or ABI. | Metadata validation is a useful foundation, but cannot by itself choose a hardware-specific build deterministically. |
| Update lifecycle | Trusted manifest verification, release-controlled trust roots, replay protection and metadata loading exist in source. | No startup coordinator, downloader, archive extraction, user-consent UI, installation, activation, health check or rollback is established by this audit. |
| Runtime artifact provenance | No selected llama.cpp version, reproducible build recipe, binary checksum, license/provenance record, or signed release artifact was found in the reviewed paths. | Do not invent a version/hash or mark any target baseline as ready. |

## Baseline target policy

The baseline should prioritize a known-good CPU-capable runtime that can operate offline, rather than assuming GPU availability. Hardware-specific acceleration packages are optional updates selected only after capability detection and explicit user consent. The baseline executable must be built and validated per operating system and CPU architecture; a single binary must not be presumed portable across targets.

| Distribution target | Baseline policy | Current release readiness |
|---|---|---|
| macOS arm64 | Package a pinned, reviewed llama.cpp CLI baseline built for arm64; validate on Apple Silicon. Metal-enabled optimization may be part of the baseline only after reproducible build and local validation evidence exists. | **Blocked:** artifact/version/hash/build recipe and bundle integration are absent. |
| macOS x86_64 | Package a pinned, reviewed x86_64 CPU baseline; validate on Intel macOS. | **Blocked:** artifact/version/hash/build recipe and bundle integration are absent. |
| Windows x86_64 | Package a pinned, reviewed Windows x86_64 CPU baseline; validate on a supported Windows host. | **Blocked:** no checked-in Windows Flutter runner scaffold was observed; artifact and packaging integration are absent. |
| Windows arm64 / other targets | Not in the initial baseline matrix. Add only after a separate support decision, packaging scaffold, runtime build and validation. | **Out of initial scope.** |

This matrix is a target policy, not a claim that the listed artifacts have been built or bundled. The first deliverable should be an approved artifact record containing at least upstream project/version or commit, source URL, build flags/toolchain, target triple, licensing notices, provenance, SHA-256, byte size, and the exact installer/resource destination. Hashes must be calculated from the actual reviewed artifacts.

## Required implementation order

1. Approve the initial supported distribution targets and choose a pinned llama.cpp release/commit after licensing and build review.
2. Create reproducible build/package steps for each approved OS/architecture. Keep generated executables out of source control unless repository policy explicitly requires otherwise; release artifacts must still be verifiably tied to the reviewed source.
3. Add a packaging gate that fails a release build when the target's baseline executable, metadata, license notice, or expected digest is missing/mismatched.
4. Integrate runtime lookup with an application-private, versioned runtime directory while preserving fail-closed path validation.
5. Implement a startup coordinator that uses the existing trusted manifest loader, performs a bounded update check, and remains usable offline when the check fails.
6. Present the exact candidate (runtime/version/target/backend/size/digest) and obtain explicit approval before any package download or executable change.
7. Implement bounded download, digest verification, safe extraction, private staging, executable health check, atomic activation where supported, and last-known-good rollback.
8. Add tests for packaging omissions, platform/backend mismatch, offline startup, declined consent, corrupt package, interrupted install, failed health check and rollback.
9. Validate the packaged baseline offline on each supported target and record machine/build evidence in `docs/history/VALIDATION_LOG.md`. CI success alone is not product acceptance.

## Security and lifecycle invariants

- Never download or install an executable solely because a manifest is syntactically valid; signature, freshness, replay, platform and policy checks must all pass.
- User approval is bound to the exact immutable candidate details; a changed candidate requires new approval.
- A failed update check or declined update must leave the existing known-good runtime usable.
- Keep the current runtime active until the staged candidate passes its health check; do not delete the rollback target prematurely.
- Do not infer GPU support from OS/CPU alone. Runtime backend selection needs a distinct, evidence-backed capability result.
- Linux CUDA target evidence is accepted only from the SystemProfiler's fixed-path, root-owned `nvidia-smi` probe with a valid NVIDIA device name, total VRAM and driver version; the probe is bounded and uses no shell or PATH-based executable lookup.
- Runtime package URLs, digests and sizes must come from release-reviewed metadata, not hand-authored placeholders.
- No tests were run as part of this repository audit.

## Related decisions and contracts

- `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-057.
- `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` — runtime update lifecycle.
- `backend/agent/inference/runtime_packages.py` — current OS/architecture package metadata contract.
- `backend/agent/inference/runtime.py` — current explicit executable resolution.


## Implementation delta (2026-10-23)

Added `backend/agent/inference/runtime_update.py` and `backend/tests/test_runtime_update.py` directly on `main`. The new explicit coordinator covers exact target selection from an accepted manifest, consent-before-download, exact byte count and SHA-256 checks, bounded ZIP extraction with path/symlink/encryption rejection, staged executable health check, and atomic active-pointer replacement while retaining previous version directories. The downloader and health check are injected; no startup network activity is enabled.

This is **not end-to-end completion**: no app/UI integration, automatic startup check, generic dependency updater, production downloader, actual runtime artifact/provenance, production trust-root, target capability probe, runtime-registry integration, or explicit rollback UI exists yet. The added tests are authored but not executed locally. Therefore release readiness remains blocked and no runtime artifact is approved.


## 2026-10-24 — Production trust and consent integration gate (AUDIT COMPLETE; BLOCKED ON RELEASE INPUTS)

### Audited source boundaries

- `RuntimeManifestTrustStore.from_mapping()` validates the trust-store schema, Ed25519 public-key encoding, duplicate IDs and revocations. The module explicitly expects trust roots to come from a reviewed application release; it does not fetch or update them.
- `DurableManifestReplayStore` deliberately requires explicit initialization and is scoped to one trust domain. The loader expects one coordinator instance per process; multi-process replay writers are not supported by this implementation.
- `TrustedRuntimePackageManifestLoader` verifies the signed payload and freshness/replay policy, validates package metadata against the allowed-host/size/platform policy, then records the accepted sequence. No production trust-store resource or approved release public key was found in the audited paths.
- `RuntimeUpdateCoordinator` requires consent before invoking the injected download callable and verifies exact archive size/SHA-256 before extraction. Existing-version reuse now compares file digests against the verified archive. However, consent is only a backend callback seam, not a user-facing approval flow bound to displayed candidate identity.
- `RuntimePackageDownloader` is a bounded HTTPS transport primitive, but it is not wired into a production acquisition coordinator or startup. Its security relies on the caller passing package metadata accepted by the trusted loader.
- Application startup has no signed-manifest retrieval/composition path, no production replay-state provisioning path, and no Desktop consent UI. The downloader is therefore not enabled for production acquisition.

### Gate decision

**Do not wire the downloader into startup or production acquisition yet.** The repository does not provide enough release-controlled inputs to safely complete that wiring: a reviewed production trust root/key, an approved signed-manifest endpoint and envelope transport contract, and the app-private replay-state lifecycle must be specified and shipped together. Do not generate or substitute a placeholder production public key, allow environment/user-supplied trust roots to establish production trust, or silently initialize/recover a missing replay checkpoint.

### Next bounded implementation slice

1. Record the approved trust-domain and production public-key provisioning decision as a reviewed release artifact; keep test-generated keys test-only.
2. Define the signed manifest endpoint and envelope transport contract, including bounded response sizes, timeout, freshness policy, allowed package hosts and offline behavior.
3. Define private per-install replay-state location, first-install provisioning, corruption/missing-state fail-closed behavior, backup/restore policy and single-process ownership.
4. Implement the acquisition service only after those inputs exist. Keep candidate identity immutable across consent and re-check that exact candidate before download; expose explicit UI approval before calling the downloader.
5. Add tests for missing/untrusted production configuration, invalid/replayed/expired manifests, candidate-change consent invalidation, offline startup, and no-download/no-activation on denial or verification failure.

This is a source/configuration audit only. No code path was wired, no production trust key or endpoint was invented, and no tests were run for this audit. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## Candidate-bound runtime consent contract (SOURCE IMPLEMENTED; VALIDATION PENDING)

The updater consent callback now receives an immutable `RuntimeCandidateConsentRequest`, not a bare package. The request binds the exact signed-manifest sequence and payload digest to runtime ID/version, OS/architecture/backend/ABI, package URL/size/SHA-256, minimum app version, license ID, source/provenance URLs, and source revision. Its canonical SHA-256 fingerprint matches the identity fingerprint emitted by the runtime-catalog API.

The callback must return a `RuntimeCandidateConsent` that matches the request's sequence, manifest digest, and candidate fingerprint. A mismatched or malformed decision fails closed before download; an explicit decline returns without downloading or creating the install root. Packages missing any required review metadata cannot be approved by the updater. This contract is not yet connected to a real Flutter approval dialog or the catalog endpoint's revalidation-to-update lifecycle, and it does not enable acquisition in the current app. No tests were run by the assistant; see `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## Post-consent manifest revalidation (SOURCE IMPLEMENTED; VALIDATION PENDING)

The runtime updater now requires a `refresh_trusted_manifest` callback and invokes it after approval but before downloading. The callback contract requires a new fetch through the release-configured `RuntimeManifestFetcher` and `TrustedRuntimePackageManifestLoader`, backed by the durable replay checkpoint; returning an old cached object is not a valid integration. The updater rejects refresh failure, a disappeared candidate, incomplete review metadata, or any fingerprint change before download. The updater uses the refreshed package object for download and verification. Focused tests were authored for changed-manifest and offline-refresh failures, but were not run by the assistant. The API/UI lifecycle is not yet connected to this updater.

## 2026-10-24 — Install-root path hardening (VALIDATION PENDING)

The updater constructor now rejects an install-root leaf that is already a symlink before calling resolve(), and rejects an existing non-directory root. This prevents silent canonicalization of the configured leaf symlink. A focused regression test was added but has not yet been run by the assistant. The check does not claim protection against all ancestor symlinks, path replacement races, or filesystem TOCTOU conditions. Production acquisition remains blocked on release-owned trust configuration and end-to-end lifecycle integration.

## 2026-10-24 — Install-root guard validation (USER-REPORTED PASS)

The developer reports `tests.test_runtime_update` passed 16/16 tests, including rejection of a symlinked configured install root; backend inference compilation and `git diff --check` completed without reported errors. This validates the focused unit behavior only. It does not cover all ancestor symlink/path replacement races, production trust configuration, end-to-end packaging, UI consent wiring, or actual runtime inference. Acquisition remains blocked.


## 2026-10-24 — Reject shared-writable runtime directories (VALIDATION PENDING)

The updater now creates the managed install root with restrictive mode intent (0700) and rejects POSIX install-root or staging directories that are group/world writable. This reduces risk from other local users modifying staged or activated runtime files. Windows ACLs are explicitly not assessed by POSIX mode-bit checks, and this is not a complete defense against path replacement races or TOCTOU attacks. Added focused tests for group-writable install-root and staging-directory rejection. Source commit: 6c28e0081005090408162be0d8246c32288bca21; test commit: a252ead29ffc2dd6da1016b915a6a65f7d3c3e0c. Validation is pending; runtime acquisition remains disabled and Native Inference acceptance remains OPEN / NOT ACCEPTED.


## 2026-10-24 — Runtime directory permission hardening validation (USER-REPORTED PASS)

The developer reports all 18 `tests.test_runtime_update` tests passed, including rejection of group/world-writable install-root and staging directories; `compileall` and `git diff --check` reported no errors. This is user-reported focused validation, not independently executed by the assistant. POSIX permission checks do not assess Windows ACLs or close all path-replacement/TOCTOU risks. Production trust configuration, UI consent wiring, packaged acquisition/rollback and real inference remain outstanding; runtime acquisition remains disabled.


## 2026-10-24 — Runtime catalog-to-installer integration trace (SOURCE AUDIT; NO TESTS RUN)

A source trace across `backend/api/native_inference.py`, `desktop/lib/services/native_inference_service.dart`, and `desktop/lib/screens/native_inference_screen.dart` confirms the following boundary:

- `POST /api/v1/native-inference/runtime-catalog/check` is the runtime-catalog entry point. It reads `MYAGENT_RUNTIME_ACQUISITION_CONFIG` and `MYAGENT_APP_STATE_ROOT`, opens an existing replay checkpoint, fetches the configured manifest, and dispatches to the trusted v1/v2 loader. Missing configuration or replay state fails closed. The endpoint returns catalog/review data; it is not an installer endpoint.
- At the time of this audit, the Flutter service had only catalog review and no runtime-specific consent submission. This historical finding is superseded by UMRMP Batch 04, which adds the authenticated v2 consent API and Desktop Approve/Decline/Defer UI; neither invokes `RuntimeUpdateCoordinator`.
- The `consent_granted` field on `POST /api/v1/native-inference/hugging-face/download` applies to a pinned Hugging Face model artifact after metadata/digest revalidation. It is not consent for installing a native runtime and must not be reused as such.
- The current API source exposes no runtime install/activate/rollback route. The updater remains a separate backend primitive whose consent and fresh-manifest callbacks have not been composed into the desktop catalog flow.
- The checked-in `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}`; therefore production catalog acquisition remains unconfigured. No trust key, endpoint, trust domain, or replay checkpoint was invented or substituted.

**Gate decision:** keep runtime download/install/activation disconnected from startup and keep Native Inference / Phase 25.7 **OPEN / NOT ACCEPTED**. Batch 04 now defines the typed candidate-bound consent API and Desktop UI, with fresh manifest revalidation before recording a decision. The next implementation slice is the v2 installer integration that consumes the exact approval once and revalidates candidate and installed-version baseline before acquisition. It must still fail closed when release-owned trust configuration or provisioned replay state is unavailable.

This entry records source inspection only. No test suite, local build, packaged app, or end-to-end runtime inference was executed by the assistant.


## 2026-10-24 — Runtime install consent API contract defined (DESIGN ONLY)

Added `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md` to specify the proposed strict request identity, candidate-bound approval/decline semantics, fail-closed orchestration requirements, response states, and ordered backend/Flutter integration gates. This is a contract document only: no install endpoint, consent UI, or runtime acquisition was added or enabled. No tests/builds were run for this documentation change. The existing blockers remain: release-owned trust configuration and replay-state lifecycle, shared fingerprint canonicalization, v2 installer lifecycle, and executable health-check policy. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-24 — Shared v1 candidate fingerprinting implemented

Added `backend/agent/inference/runtime_candidate_identity.py` as the single canonical identity/fingerprint implementation for schema-v1 runtime candidates. The review-only v1 catalog and consent request builder now use it; regression tests cover fingerprint parity and malformed manifest identity rejection. Schema v2 intentionally retains its distinct identity contract. This is a source change with tests added but not executed by the assistant; local validation is pending. No installation route or runtime acquisition was enabled. Production trust/replay lifecycle, v2 installer support, health-check policy and packaged rollback E2E remain blockers.


## 2026-10-25 — Pinned local llama.cpp build and normalized archive packager (VALIDATION PENDING)

Added `backend/scripts/build_llama_cpp_runtime.py` and focused tests in `backend/tests/test_build_llama_cpp_runtime.py`. The builder requires an exact 40/64-character lowercase Git object ID, official upstream origin, clean checkout, valid submodule state, and a native host/target OS+architecture match before invoking CMake. It uses an explicit Release/Ninja configuration, disables native CPU tuning and OpenMP, selects one declared CPU/Metal/CUDA/Vulkan backend, builds `llama-cli`, installs to a temporary staging tree, and emits a TAR.GZ with normalized archive metadata. It refuses to overwrite an existing output and rejects unsafe installed paths/special files; in-root file symlink aliases are materialized as regular archive files because the current artifact inspector rejects symlink entries.

**Important limits:** only native macOS/Windows targets are accepted by this first version; cross-compilation and Linux are not implemented. CMake/Ninja/compiler versions are not pinned. Normalized archive metadata is not the same as bit-for-bit reproducible native binaries. The report explicitly leaves binary/source linkage, upstream provenance, and runtime trust unverified. The output is not signed and must not enable acquisition.

**Validation pending:** the assistant did not execute tests or a native build. From `backend/`, run:
```bash
python -m unittest tests.test_build_llama_cpp_runtime tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact tests.test_prepare_runtime_manifest_v2 tests.test_sign_runtime_manifest_v2 -v
python -m compileall -q scripts/build_llama_cpp_runtime.py tests/test_build_llama_cpp_runtime.py
 git diff --check
```
Only record a PASS after reviewing actual local output. Production trust remains empty/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## Validation update — 2026-10-25 (focused unit tests PASS; native build pending)

The developer reports local validation from `backend/` completed: the focused release-tooling unittest suite passed with 18 tests in 0.928s (`OK`), and `compileall` plus `git diff --check` completed without reported errors. The packager tests mock CMake build commands; this validates packaging/test logic, not a real native build. Next gate is a real macOS arm64 build from a clean official checkout pinned to an exact Git object ID, followed by artifact report review and real GGUF inference. CMake/Ninja/compiler/SDK versions are not pinned, and reproducible native binaries are not claimed. Keep acquisition disabled/fail-closed.


## 2026-11-21 — UMRMP Batch 04 consent API/UI source update (LOCAL VALIDATION PENDING)

The older audit statements above that no consent API or Desktop controls exist are historical and superseded by Batch 04. Current source registers the authenticated UMRMP v2 endpoints `POST /api/v1/native-inference/runtime-consent/review` and `POST /api/v1/native-inference/runtime-consent/decisions`, with a lazy provider that re-fetches and verifies the signed manifest against the existing replay checkpoint before review and again before recording a decision. The Desktop Native Inference screen exposes candidate-bound Approve/Decline/Defer and separate update confirmation. Approval is short-lived, one-time and bound to the exact previous installed version for updates. No endpoint or UI action starts download/install/activation.

The macOS AppDelegate now passes the signed bundle's `CFBundleShortVersionString` as `MYAGENT_APP_VERSION` and passes the acquisition config only through the validated bundled-resource reader. The checked-in resource remains `{}`, and the canonical replay checkpoint is not provisioned by this batch, so production candidate review correctly fails closed. Local Backend/Flutter/Xcode validation is pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-11-25 — Local Debug Backend config handoff correction

The Debug Runner already supported an external Development config path, but the documented source-checkout workflow starts Backend directly through `backend/scripts/run_local_backend.sh`; that script did not pass the config and also omitted `MYAGENT_APP_VERSION`. The launcher now derives the version from the selected app bundle and optionally loads the explicit external config via the Batch 06 strict bounded loader. It rejects config inside the app bundle, and with no path clears inherited trust/debug variables. This is Debug-only; Release still accepts only its bundled resource and does not inherit caller config. Replay provisioning remains a separate explicit one-time operation. Source commits: `ff789263129ef6ad3ee0989eff0ed61feaa30403`, `c99af93cd0b1b6ade8177a728746889866cd7d42`, `34369773dfe869ceb4326f650fe927963d402a0b`, `572a39093ec1520b40d8cf932ffa412dfdbe8535`, `71c8261fb4be5f4962796cba091d50040d44280b`. Developer-local macOS validation is pending; no trust config or replay state is fabricated.


## 2026-11-29 — Structured native build evidence

The llama.cpp Builder now reads the generated `CMakeCache.txt` after configuration and fails closed if the effective Release/Ninja/backend/build-feature values differ from the requested configuration. It records:
- SHA-256 of the complete CMake cache;
- selected effective CMake feature values;
- CMake version, C++ compiler path/ID/version and CMake generator executable path;
- exact recursive submodule status lines for the pinned source checkout;
- an explicit limitation statement.

Use `--report-output <new-path>` to persist a separate JSON build report. The output is created atomically with restrictive POSIX permissions and is never overwritten. Keep it alongside the console log, independent archive audit, measured archive digest and CLI smoke evidence.

This is diagnostic/review evidence only. The report is not signed or independently attested; its cache digest does not prove that the packaged executable was built from the stated source revision. Source-to-artifact linkage, reproducibility, upstream provenance, publisher identity and Runtime trust remain separate review gates. No trust root, manifest, endpoint, digest or installability state is created by this feature.
