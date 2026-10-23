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
