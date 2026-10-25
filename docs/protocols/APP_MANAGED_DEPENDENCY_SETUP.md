## 2026-10-25 — Explicit development trust-state setup (VALIDATION PENDING)

Added an explicit POST /api/v1/native-inference/runtime/security/setup API and Desktop action to provision a sequence-zero anti-replay checkpoint only after valid acquisition configuration is supplied and the user confirms. Existing state is validated but never reset; corrupt/partial state fails closed. Catalog review and install remain user-triggered. The packaged acquisition config remains empty. Tests were added but have not been run.

---

## 2026-10-25 — Development runtime installation API/UI slice (VALIDATION PENDING)

The backend now exposes explicit `POST /api/v1/native-inference/runtime/install` for schema-v2 signed manifests. It requires explicit consent bound to the dependency-closure fingerprint, re-fetches/re-verifies the manifest after consent, requires signed license/source/immutable-revision/provenance metadata for every required package, performs RAM/disk preflight, downloads only allowlisted HTTPS artifacts without redirects, verifies size and SHA-256 through the existing coordinator, health-checks entrypoints, and atomically activates the closure. The Desktop screen now displays closure/resource/provenance details and offers install only when the catalog marks a candidate installable. The inference registry is refreshed after activation.

The initial API integration caps aggregate downloads at 512 MiB because the coordinator currently buffers the verified closure in memory; larger candidates fail closed. Progress streaming and cancellation are not implemented yet. The packaged acquisition configuration remains empty and must not be filled with guessed values. Tests have been added but not run in this environment; no end-to-end runtime/model generation is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

# App-Managed Dependency Setup Contract

**Status:** REQUIRED PRODUCT CONTRACT; IMPLEMENTATION OPEN  
**Date:** 2026-10-24  
**Related:** `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`, `docs/protocols/LOCAL_GGUF_INFERENCE.md`, ADR-060/061/062, Native Inference / Phase 25.7.

## 1. Product invariant

A user must be able to use every supported MYAGENT capability without separately installing its runtime/dependencies, opening a terminal, or manually creating application-managed directories. MYAGENT provides the complete supported setup lifecycle inside Desktop UI.

This applies to development and packaged use. A Release build is not a prerequisite for exercising a supported local development workflow; the development launcher must use the same app-managed lifecycle with development-appropriate trust configuration, without weakening artifact verification.

## 2. Required user experience

1. On the Native Inference screen, show runtime readiness and a clear **Set up runtime** action when no compatible runtime is available.
2. Explain candidate identity, supported OS/architecture/backend/ABI, license/source/provenance, required dependencies, download and unpacked sizes, disk/RAM requirements, and any limitations before consent.
3. Create the app-owned storage directories through an explicit setup operation using platform-appropriate private permissions. Do not require environment variables or pre-created directories from end users.
4. Obtain explicit consent tied to the reviewed candidate fingerprint and complete required dependency closure.
5. Revalidate trust, candidate identity and resource availability after consent; provide progress and cancellation for download/install.
6. Download only from reviewed HTTPS origins with bounded redirects/bytes/time, then verify exact size and cryptographic digest from the trusted signed manifest.
7. Safely extract to a private staging directory; reject traversal, symlinks, special files, duplicate paths, excessive entry counts, and unpacked-size overflow.
8. Verify the complete dependency closure and entrypoint, run a bounded health check, then atomically activate the version.
9. Preserve the last known-good runtime; failed install/health check must not replace it. Expose deterministic failure/retry/rollback status.
10. Manage models separately: allow in-app search/review/download and local-file selection; verify pinned revision and digest, preflight resources, and never execute a model artifact as code.
11. Run a prompt from the same UI after setup and display the actual generated response. Runtime/model readiness must not be inferred from file presence alone.
12. No setup flow may invoke Homebrew, another external package manager, shell commands, global PATH mutation, system-wide installation, or require user terminal interaction.

## 3. Trust and fail-closed rules

- Runtime artifacts and every required dependency must be covered by a release-reviewed trust chain and complete immutable dependency closure.
- A digest retrieved from the same untrusted artifact origin is not sufficient provenance.
- Do not invent production endpoints, host allowlists, public keys, trust domains, release manifests, or replay checkpoints.
- The current bundled `desktop/macos/Runner/runtime-acquisition-config.json` value `{}` must remain unchanged until release/security owners provide reviewed values.
- Startup may report status but must not download, install, provision replay state, activate a runtime, or load a model implicitly.
- Invalid trust, incomplete closure, unsupported target, insufficient disk/RAM, transfer/verification/extraction/health-check errors all block activation.
- Packaged runtime acquisition must remain disabled while the bundled trust configuration is empty. A development run may use only a separately supplied, reviewed development trust configuration and a provisioned replay checkpoint; it must retain signature, digest, closure, consent, resource and safe-extraction checks. Passing unit tests alone does not establish packaged acceptance.

## 4. Current implementation gap

### Launcher integration audit (2026-10-24)

The macOS packaged launcher explicitly passes `MYAGENT_APP_STATE_ROOT`; the Windows equivalent has not been located or implemented in the current repository. Flutter service regression tests now cover the managed-storage API contract but are not yet locally validated. Until Windows launch ownership is implemented and tested, do not claim cross-platform app-managed storage. No fallback path or user-managed environment variable should be introduced as a workaround.


The first storage slice now provisions private `runtimes/` and `models/` directories under the launcher-provided application state root through an explicit Desktop action, and the HF downloader uses the app-managed model directory. This slice has focused tests committed but local validation is pending. The GGUF generation endpoint resolves an already-configured executable or the v2 active-runtime pointer. The explicit runtime install API/UI is now wired but is usable only when a valid signed schema-v2 manifest, complete dependency closure, reviewed license/provenance metadata, and existing replay checkpoint are supplied. The packaged acquisition configuration remains empty. The current API buffers package bytes and caps the aggregate at 512 MiB; progress streaming, cancellation, packaged validation, and real download-to-generation E2E remain incomplete. This is not yet an accepted self-contained setup experience.

Do not ask users to work around these gaps by installing llama.cpp through a terminal. Implement the app-managed lifecycle under the trust constraints above.

## 5. Implementation batches and acceptance criteria

### Batch 1 — Managed storage and setup status
- Resolve per-user application-owned runtime/model roots through the platform launcher.
- Create directories only through an explicit setup action with restrictive permissions; reject symlink/unsafe roots.
- Remove the end-user requirement to configure `MYAGENT_MODEL_STORE_ROOT` manually.
- Report runtime/model setup state and deterministic errors in Desktop.
- Add unit/API/UI tests for missing roots, creation, permissions, unsafe roots and restart persistence.

### Batch 2 — Trusted runtime candidate and dependency closure
- Integrate schema-v2 into signature verification, trusted loading and catalog responses without weakening schema-v1 behavior for existing callers.
- Require a complete exact dependency closure, target compatibility, license/provenance, size/digest and resource requirements.
- Candidates remain non-installable until all gates are satisfied.
- Add positive, negative, compatibility and tamper tests.

### Batch 3 — In-app download/install/activation
- Add explicit consent, revalidation, resource preflight, cancellable bounded transfer, digest/size verification, safe extraction, health checks, atomic activation and rollback.
- Add deterministic progress/error states and no-shell guarantees.
- Add fault-injection tests for every stage and prove the prior active runtime survives failures.

### Batch 4 — End-to-end in-app inference
- From a clean supported development environment, open MYAGENT, set up the runtime in the UI, download or select a model in the UI, submit a prompt, and receive a real model response.
- No external package manager, terminal commands, manually created directories, or preconfigured runtime path may be required.
- Validate on macOS and Windows before claiming cross-platform support; run backend tests, Flutter analyze/test, platform packaging tests, and real-model smoke tests.
- Keep Native Inference / Phase 25.7 OPEN / NOT ACCEPTED until the applicable acceptance evidence is recorded.

## 6. Required evidence

For each batch record changed files, tests/commands and actual results, platform/runtime/model identity, download digest, setup/generation outcome, commit SHA, and known limitations in the validation log and changelog. Source presence or mocked tests alone do not prove real dependency installation or model generation.


## Development launcher integration status (2026-10-24)

The macOS Debug `AppDelegate` now searches for a source checkout containing `backend/main.py` and an executable, regular, non-symlink `backend/.venv/bin/python`. When found, it launches the backend without a shell and explicitly passes `MYAGENT_APP_STATE_ROOT`, `MYAGENT_MANAGED_RUNTIME_ROOT`, and `MYAGENT_MODEL_STORE_ROOT`. XCTest coverage has been added for locator behavior; local macOS/XCTest/Flutter validation is still pending. The Flutter supervisor continues to reuse any already-healthy backend, so a separately started backend with a missing state-root environment may still be reused; this requires explicit follow-up rather than assuming its environment is correct.

This is macOS Debug source-checkout support only. Windows launcher ownership remains unverified. Before enabling runtime installation, locally validate the storage/API test set recorded in docs/history/VALIDATION_LOG.md. The current catalog is review-only and candidates remain non-installable until the trusted schema/dependency lifecycle is wired end-to-end.


## In-screen prompt handoff (2026-10-25; VALIDATION PENDING)

The Native Inference screen now lists managed GGUF artifacts and provides a direct prompt/response runner after download. This is an incremental user-experience improvement, not completion of the self-contained setup contract: it still requires an already-configured compatible runtime, supports a single prompt per invocation, and does not provision or install runtime dependencies. Local Flutter validation and a real-model smoke test remain required. Runtime acquisition stays disabled until the release-owned trust artifact, replay-state provisioning, schema-v2 installer lifecycle, health-check/rollback, and packaged E2E gates are accepted.
