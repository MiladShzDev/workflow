> **Status update — 2026-10-27: RETIRED FOR THE BUNDLED macOS ENGINE PATH.** The runtime-catalog API and source-build fallback route/UI have been removed from the active app surface. This document is retained as historical design context only; do not use it as current operational guidance. No claim is made that bundled engine artifacts are present or validated. See `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md` and `docs/history/VALIDATION_LOG.md`.

# Runtime catalog download and local installation

**Product behavior:** MYAGENT discovers runtime releases from an embedded source catalog and official upstream APIs, then installs only a separately trusted, signed runtime package on the user's own device. No dedicated MYAGENT artifact-hosting server is required.

## Intended flow

1. Read the checked-in runtime source catalog and detect OS, CPU architecture, ABI, and verified backend capabilities.
2. Query the configured official publisher API using bounded HTTPS requests; reject redirects, unexpected hosts, malformed responses, oversized metadata, and incompatible target candidates.
3. Display discovered release assets as **discovery-only**. A release API response, asset name, source URL, or API-reported digest is not a signed MYAGENT runtime manifest and never authorizes installation.
4. Require the candidate to be represented by the trusted signed runtime manifest. The app verifies signature, freshness/replay state, target compatibility, dependency closure, artifact size, and SHA-256 before extraction or activation.
5. Require explicit user consent bound to the selected candidate fingerprint.
6. Store the verified runtime in MYAGENT's managed local runtime directory and validate the entrypoint.
7. Run a real generation smoke test with a compatible local GGUF model before reporting inference as operational.

## Source discovery versus installation trust

- **Embedded catalog:** declares approved upstream repositories, official API endpoints, supported target tuples, and conservative asset-selection policy. It is policy/configuration, not a source of artifact trust.
- **Official source discovery:** obtains current release metadata directly from the publisher. Results can change and must be treated as untrusted input.
- **Signed runtime manifest:** remains the authorization boundary for packages that can be installed. The existing signature, anti-replay, host allowlist, digest, size, dependency and installer checks remain mandatory.
- **Installation location:** the user's computer. Runtime binaries must not be installed on a remote server on the user's behalf.
- **Model catalogs:** Hugging Face/Ollama model discovery is separate from inference-runtime discovery.

## Fail-closed requirements

- Never install directly from a source-discovery result.
- Never treat a digest supplied by the same unauthenticated metadata response as a substitute for the trusted signed manifest.
- Do not install when trust configuration, valid signature, freshness/replay state, exact target compatibility, archive integrity, dependency review, explicit consent, or safe extraction checks are missing.
- Do not report generation enabled until the installed runtime passes the actual adapter/model smoke test.
- Never infer Linux support unless its target detector, builder, adapter and test coverage explicitly support it.

## Current implementation status

The repository now has an embedded official-source catalog and a read-only llama.cpp release discovery module/API. These report candidates as non-installable; they do not download or activate discovered assets. The existing signed-manifest installation route remains the only installation path. Runtime acquisition is still disabled when trusted configuration is absent. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED until release trust inputs and target-machine installation-to-generation evidence exist.
