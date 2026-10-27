# Local-only llama.cpp runtime setup

**Status: setup contract; no runtime artifact is present or accepted yet.**

## Decision

MYAGENT's default distribution mode is local-only. It must not download, update, or bootstrap the llama.cpp runtime from the internet. Model acquisition is a separate lifecycle and is not changed by this decision.

The Native Inference status response reports:
- `runtime_distribution.mode = local_only`
- `remote_acquisition_enabled = false`
- `local_runtime_configured` based on the currently resolved runtime
- `setup_required` and `LOCAL_RUNTIME_NOT_CONFIGURED` when no runtime resolves

The status fields are diagnostic; they do not certify a binary's provenance. Runtime acquisition remains fail-closed when release trust configuration is absent or invalid.

## Supported local preparation path

1. Obtain or prepare a local, clean llama.cpp source checkout through a separately reviewed/offline transfer process. Do not run `git fetch`, `git clone`, package-manager downloads, or other network retrieval as part of MYAGENT setup.
2. Verify the checkout's immutable commit ID, official upstream origin metadata, clean working tree, and initialized submodules. The source must already exist locally.
3. On the target machine, run the repository's `backend/scripts/build_llama_cpp_runtime.py` builder against that checkout. For Apple Silicon, the build must target `darwin/arm64/metal/macos-arm64` and use Metal; do not cross-compile or infer Metal support from the device name.
4. Inspect the resulting local archive and record its SHA-256 and size. A locally calculated digest detects later changes but does not independently prove provenance.
5. Before runtime activation is implemented for this local-only flow, do not fabricate a signed manifest, replay checkpoint, or active-runtime pointer. Keep the artifact staged and report runtime as not configured.
6. Validate the actual packaged executable with `--version`, then run the adapter smoke test with a separately available local GGUF model. Only after that may the runtime be considered operational; the broader Native Inference phase remains open until end-to-end generation is demonstrated.

## What is intentionally not provided

- No automatic network download or update of the runtime.
- No guessed executable path and no trust-by-filename.
- No activation based only on a user-supplied SHA-256.
- No claim of Metal support, package provenance, or successful inference without target-machine evidence.
- No production signing key, remote endpoint, or remote runtime manifest is required for the local-only path.

## Current blocker

No local llama.cpp checkout, built runtime archive, packaged executable, or verified GGUF generation evidence has been supplied. Therefore this repository change records the selected policy and reports setup state; it does not claim to have built, installed, or executed the runtime.
