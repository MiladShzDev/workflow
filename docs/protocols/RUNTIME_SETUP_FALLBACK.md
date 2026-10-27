> **Status update — 2026-10-27: RETIRED FOR THE BUNDLED macOS ENGINE PATH.** The runtime-catalog API and source-build fallback route/UI have been removed from the active app surface. This document is retained as historical design context only; do not use it as current operational guidance. No claim is made that bundled engine artifacts are present or validated. See `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md` and `docs/history/VALIDATION_LOG.md`.

# Runtime Setup and Source-Build Fallback

**Status:** IMPLEMENTED IN SOURCE; LOCAL VALIDATION PENDING; RELEASE ACCEPTANCE BLOCKED  
**Related:** ADR-055, ADR-061, `RUNTIME_RELEASE_SIGNING.md`, `LLAMA_CPP_OFFICIAL_DISCOVERY.md`

## Purpose

Provide an explicit, user-approved fallback when MYAGENT cannot install a compatible signed runtime package. The fallback is not a second trust or activation path.

## Runtime installation priority

1. Detect the exact host target and inspect the official upstream release feed for candidate assets.
2. Install only a package represented by a valid, fresh, replay-protected, Ed25519-signed Runtime Manifest v2 and passing the existing installer’s exact size/SHA-256, archive policy, dependency-closure, staging, health-check and atomic activation gates.
3. If no compatible signed package is available, show the catalog/configuration reason and the read-only official-source candidates. These candidates are never installable by source discovery alone.
4. Offer source-build fallback only after explicit user consent. Require an immutable 40- or 64-hex source commit, the exact official `https://github.com/ggml-org/llama.cpp.git` source (cloned into app-managed storage when no configured checkout is supplied), a clean checkout, detected target and required local build tools.
5. Treat the resulting archive as an **untrusted build candidate**. Do not sign it with a production key, install it, activate it, or report runtime readiness automatically.

## API contract

- `GET /api/v1/native-inference/runtime-setup/diagnostics`: reports host target, runtime acquisition configuration state, build-tool presence, source checkout readiness, and separate false-by-default trust/inference/ready flags. No network or filesystem mutation.
- `POST /api/v1/native-inference/runtime/build-tools/install`: requires exactly `{"consent_granted": true}`. Current automatic installation support is macOS only and requires Homebrew already installed at `/opt/homebrew/bin/brew` or `/usr/local/bin/brew`. It invokes only the fixed `brew install cmake ninja` argument list with `shell=False`. It does not bootstrap Homebrew or install Xcode Command Line Tools; if Apple Clang/Command Line Tools are absent, the app reports that separate prerequisite rather than silently triggering Apple's installer. Windows and other platforms receive an explicit unsupported-platform result rather than a guessed installer.
- `POST /api/v1/native-inference/runtime/build/source`: requires exactly an immutable source revision, an allowlisted backend and explicit consent. Uses the fixed upstream repository and verifies checkout HEAD and clean Git status before calling `build_llama_cpp_runtime.py`. The build output is retained under app-managed state and is returned as `built_untrusted_candidate`, never as installable/ready.

## Trust and readiness invariants

- HTTPS, an official repository URL, a release tag, filename matching, or an upstream API SHA-256 field is not by itself MYAGENT installation authorization.
- Runtime installation continues to require the release-owned signed Manifest v2, configured public trust root/host allowlist and existing replay state.
- Build success and `llama-cli --version` are not proof of successful model generation.
- A runtime is not accepted as ready until signature/trust, exact artifact digest, and real GGUF generation have independent evidence.
- Runtime/model discovery, source build, runtime installation, activation and generation are distinct lifecycle steps.
- No production signing key, signed manifest, production endpoint or bundled trust root is created by these APIs.

## Known blockers

- No release-owned production signing key, public trust config, approved manifest endpoint/host allowlist, or signed runtime archive is currently provisioned.
- Automatic build-tool installation is currently implemented only for macOS with existing Homebrew. Windows toolchain setup remains an explicit platform-specific follow-up.
- The build endpoint requires the user to provide a pinned immutable source commit; discovery currently returns a release tag and must not be mistaken for that commit. The source checkout is fetched from the fixed official repository only after explicit build consent, then checked for exact HEAD and clean status.
- A real packaged llama.cpp invocation with a pinned GGUF model and a successful generation response has not been evidenced.
- Local Backend/Flutter tests, analyzer, build and install-to-generation E2E remain pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
