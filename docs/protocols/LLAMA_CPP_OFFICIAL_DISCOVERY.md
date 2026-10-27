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
