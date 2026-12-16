# llama.cpp official release discovery

## Policy source

The embedded policy is `backend/agent/inference/runtime_source_catalog.json`. It pins discovery to the official `ggml-org/llama.cpp` repository and its GitHub Releases API. It currently describes target tuples already represented by the existing platform target contract; it does not declare Linux support.

## API

`GET /api/v1/native-inference/runtime-catalog/official-sources` detects the current target and reads the latest release metadata from the official GitHub API. Requests are bounded, environment proxy settings are ignored, redirects are rejected, and URLs/hosts, response shape, asset size, and candidate names are checked.

The API is read-only. It does not download release assets, create trust configuration, write anti-replay state, or activate a runtime.

## Trust boundary

Every candidate is returned with `installable=false`. An upstream API digest is useful review metadata but does not authorize execution. Installation must still resolve to the exact package in the trusted signed runtime manifest and pass the existing fingerprint-bound consent, dependency closure, SHA-256/size verification, safe extraction, and health-check path.

Filename classification is deliberately conservative and heuristic. It can miss valid assets and is not proof of backend capabilities or ABI compatibility. Before any candidate becomes installable, the release asset must be reviewed and represented in a signed manifest with correct target, entrypoint, dependency, resource and provenance metadata.

## Current limits

- Discovery is implemented for llama.cpp only.
- The current target allowlist is limited to target tuples represented in the existing platform detector.
- No official asset is automatically downloaded or installed by this discovery endpoint.
- Production signing keys, trusted release configuration, a reviewed release artifact and real Apple Silicon Metal install-to-generation evidence remain outstanding.

## Developer validation gate

Run from `backend/` in the developer checkout after syncing `main`:

```bash
python -m unittest tests.test_official_runtime_catalog tests.test_official_runtime_discovery_api tests.test_runtime_catalog_check_api tests.test_runtime_install_operations tests.test_runtime_release tests.test_verify_runtime_release -v
python -m compileall -q api/native_inference.py agent/inference/official_runtime_catalog.py agent/inference/runtime_packages.py tests
git diff --check
```

These tests validate discovery, endpoint contract, fail-closed catalog checks, install-operation state, and release-signing verification. They do not validate a real upstream download or a native runtime build.

## Target-device release and inference gate

On the actual supported target device, the release owner must:

1. Inspect the discovery endpoint output and select a specific official release asset only after reviewing the release/tag, asset name, target, license and provenance.
2. Check out the exact official `ggml-org/llama.cpp` source revision in a clean checkout. Build/package it with `backend/scripts/build_llama_cpp_runtime.py` using the immutable source revision and the builder's supported target/backend options.
3. Inspect the resulting archive with `backend/scripts/inspect_runtime_artifact.py`; retain the report, source revision, build logs, package size and SHA-256.
4. Create a manifest draft using the repository's runtime-manifest preparation tooling, review the exact package URL/host, target tuple, entrypoint, dependencies and provenance, then sign it with the release-owned Ed25519 key via the existing release tooling. Never create or commit a production private key in the repository.
5. Publish the signed envelope and artifact to the approved official/release-owned HTTPS host, provision the corresponding public trust configuration and replay-state location through the documented release process, and verify the published envelope with `backend/scripts/verify_runtime_release.py`.
6. From a clean app install on the target machine, confirm catalog discovery, signed-manifest verification, explicit install consent, download digest/size verification, safe extraction, activation and rollback behavior.
7. Load a compatible local GGUF model and execute a real prompt through the MYAGENT adapter. Capture the OS/CPU/backend, exact runtime and model revisions, command/test output and logs as acceptance evidence.

Do not mark runtime acquisition or generation operational from unit tests alone. This release gate requires the actual target device; a non-Apple-Silicon environment cannot prove Metal inference.
