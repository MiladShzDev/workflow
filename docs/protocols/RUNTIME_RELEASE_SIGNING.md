# Runtime release trust and signed package preparation

**Status: tooling scaffold only; production trust and package release remain blocked.**

This repository's runtime installer accepts only the signed Runtime Manifest Contract v2 flow. A release must not enable runtime acquisition until a reviewed application bundle contains a valid public trust configuration, a signed manifest is published at the configured HTTPS endpoint, every package artifact is built from a reviewed immutable source revision, and package/license/provenance metadata is complete.

## Trust boundary

- Keep the Ed25519 private signing seed in an approved secrets manager or protected release environment. Never commit it, place it in the desktop bundle, pass it as a command-line argument, or print it to logs.
- The app bundle contains only the public key in `runtime-acquisition-config.json`. That file is trust policy, not a secret; changing it requires a reviewed application release.
- The signed envelope signs the exact UTF-8 bytes of the manifest payload. The payload is base64url-encoded without padding and the envelope signature is Ed25519.
- Artifact authenticity is bound by the signed manifest's exact SHA-256 and size. The release preparation tool checks local artifact bytes before it signs.
- Publish manifest and artifacts only to reviewed HTTPS hostnames. Redirects are rejected by the client; include the exact endpoint and artifact hosts in the allowlist.
- Use monotonically increasing `manifest_sequence` values and a bounded validity window. Never reuse a sequence for different payload bytes.
- Provision replay state only through the reviewed application/release lifecycle. Do not silently initialize or overwrite a user's checkpoint during catalog checks.

## Current tooling

The script `backend/scripts/runtime_release.py` provides two commands:

1. `render-config` derives the public Ed25519 key and emits the exact release-owned config schema expected by `RuntimeAcquisitionConfig.from_mapping`.
2. `sign-manifest` parses the v2 contract, requires complete license/source/revision/provenance metadata, checks each local archive against its manifest size and SHA-256, then signs the exact original manifest bytes. It refuses to overwrite an existing output.

Run from `backend/` with the repository's pinned dependencies installed. The signing key environment variable must contain the canonical, unpadded base64url encoding of a raw 32-byte Ed25519 seed. The signing command also rejects malformed, future-issued, or expired manifests; the default variable is `MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY`. Use a dedicated production key generated and stored outside this repository.

Example commands (replace every angle-bracket placeholder with reviewed release values; these are templates, not live endpoints or credentials):

```sh
export MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY='<base64url-encoded 32-byte seed from secret manager>'

python -m scripts.runtime_release render-config \
  --manifest-endpoint 'https://<reviewed-host>/<path>/manifest.json' \
  --allowed-host '<reviewed-host>' \
  --trust-domain '<stable-production-trust-domain>' \
  --key-id '<release-key-id>' \
  --output '<release-staging>/runtime-acquisition-config.json'

python -m scripts.runtime_release sign-manifest \
  --manifest '<release-staging>/manifest-v2.json' \
  --artifact-dir '<release-staging>/artifacts' \
  --allowed-host '<reviewed-host>' \
  --key-id '<release-key-id>' \
  --output '<release-staging>/manifest-envelope.json'
```

For `sign-manifest`, each `artifact_url` path basename must identify one unique regular file in `--artifact-dir`. The tool validates local file bytes against `archive.size_bytes` and `archive.sha256` before signing. It does not build or audit the runtime executable itself.

## Required release gates

1. Select and review an upstream runtime source, immutable commit, license, build flags, supported backend/ABI, entrypoint and dependency closure for each target. Do not describe an arbitrary upstream binary as an approved runtime.
2. Produce target-specific archives in controlled reproducible/traceable builds. Run malware/security review and execute the runtime's version/help or health check on each target OS/architecture. No cross-target candidate should be inferred from OS alone.
3. Populate the v2 manifest with measured archive/unpacked sizes, SHA-256, exact target tuple, entrypoint, capabilities, dependency closure, source revision, license and provenance URL. Required dependency closure must be complete and target-compatible.
4. Generate config and signed envelope using the release secret environment. Verify the generated envelope against the public key using the project's verifier and review the exact payload digest and sequence.
5. Publish immutable artifact URLs and the envelope to the reviewed host. Confirm response content type/size, no redirects, allowlist, expiration, sequence policy, and cache/CDN behavior.
6. Replace the intentionally empty `runtime-acquisition-config.json` only in the reviewed signed application packaging source; verify the macOS and Windows launchers deliver the exact bounded resource to the backend. Never load trust policy from arbitrary inherited environment or user-writable state.
7. Review replay-checkpoint provisioning and recovery/rotation procedures. The initial sequence-zero checkpoint must be explicitly provisioned for the same stable trust domain without overwriting an existing checkpoint.
8. Run the focused signing, manifest, fetcher, catalog and install tests; then build and test the packaged macOS and Windows applications. Test missing/invalid config, unknown/revoked keys, tampering, expired/future manifests, replay/downgrade, wrong target, artifact size/hash mismatch, unsafe archives, consent cancellation, health-check failure, rollback, and successful installation on clean machines.
9. Enable production acquisition only after release/security review explicitly approves the actual endpoint, trust root, artifacts, and validation evidence. Until then, keep the bundled config empty and installation fail-closed.

## Not yet supplied

The repository/tooling environment does not provide a production signing key, approved artifact host/manifest endpoint, approved immutable upstream runtime build, or real target-specific runtime archives. Consequently this change does **not** create a production trust root, sign production packages, publish artifacts, replace the empty app-bundled config, or enable installation. These are intentional security gates, not placeholders to fill with guessed values.


## Offline release-candidate verification gate

After rendering the release-owned public config and signing the manifest, run the independent verifier from `backend/` before any publication:

```sh
python -m scripts.verify_runtime_release \
  --config '<release-staging>/runtime-acquisition-config.json' \
  --manifest '<release-staging>/manifest-v2.json' \
  --envelope '<release-staging>/manifest-envelope.json' \
  --artifact-dir '<release-staging>/artifacts'
```

The command verifies the config schema and active public trust roots, exact equality between manifest bytes and the envelope payload, Ed25519 signature and validity window, Runtime Manifest v2 contract/allowlist, required source/license/provenance metadata, and every local archive's measured size and SHA-256. It rejects symlinked inputs/artifacts, duplicate JSON keys, malformed payload encoding, and mismatched/tampered files. A successful result is explicitly a local candidate verification only: it does not publish, inspect/build the executable, prove upstream provenance, provision production replay state, change the app-bundled config, or enable runtime acquisition. The verifier uses a sequence-zero checkpoint only to validate a staged candidate; production replay acceptance must still be tested against the actual provisioned trust-domain checkpoint through the application flow.

Focused tests: `python -m unittest tests.test_runtime_release tests.test_verify_runtime_release -v`. Run these locally from `backend/`; do not treat source commits or CI results as a substitute for local evidence.


## Local-only product mode decision — 2026-10-27

The selected product behavior is **catalog download with installation on the user's own device**. The catalog and signed artifact may be served by a trusted HTTPS endpoint; no separate application server is required as the installation destination. Missing trust configuration keeps acquisition disabled (fail-closed). See [Runtime Catalog Download and Local Installation](LOCAL_RUNTIME_SETUP.md).


## Batch 06 packaged release-input preflight

`backend/scripts/runtime_batch06_preflight.py` is a read-only acceptance aid for a built macOS app bundle. Run it from `backend/` after release-owned inputs and the existing replay checkpoint have been provisioned:

```sh
python -m scripts.runtime_batch06_preflight \
  --app-bundle '/absolute/path/to/MyAgent.app' \
  --app-state-root '/absolute/path/to/application-state' \
  --app-version '<exact bundled app version>'
```

The command reads only `Contents/Resources/runtime-acquisition-config.json` from the supplied app bundle, opens (but never creates or updates) the existing trust-domain replay checkpoint, fetches and verifies the current signed manifest against that checkpoint, resolves the exact local host target, and requires signed probe policy plus complete review metadata for every compatible candidate dependency closure. It rejects missing/empty config, missing or unsafe replay state, invalid signatures/freshness/replay, no compatible candidates, incomplete review metadata, or missing probe policy.

The output is **release-input verification only**. It does not download/install packages, execute probes, activate/rollback a runtime, verify the packaged inference executable, run model inference, provision replay state, or enable acquisition. On Darwin it explicitly reports that hard memory isolation is not provided. The ADR-066 bundled-engine inference gate remains separate. A successful preflight must never be recorded as Batch 06 acceptance.

Focused local validation is pending. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`.


**Evidence boundary clarification:** `release_policy_inputs_verified` means only that the packaged config parses, the existing replay state loads, the currently fetched manifest verifies against that state, compatible candidates resolve for the detected host, and their dependency-closure probe policies/review metadata are present. This command does **not** verify the app bundle's code signature, download or hash the Runtime archive bytes, execute the signed probes, install/activate/rollback a package, or test inference. Those remain independent release acceptance steps. `Contents` and `Resources` symlinks are rejected. Local tests for this command are still pending.

## Batch 06 packaged app-signature verification

`scripts.runtime_batch06_preflight` now invokes `/usr/bin/codesign --verify --deep --strict --verbose=2` against the canonical macOS app bundle before reading release configuration. A successful result proves sealed-code signature integrity only; it does not establish an approved Team ID or notarization.

## Batch 06 packaged activation / rollback / recovery exercise

After a real signed app bundle, production public trust config, existing replay checkpoint, signed manifest and actual Runtime dependency closure have been provisioned, invoke the opt-in mode through the backend executable inside the signed app bundle. The PyInstaller entrypoint includes the acceptance modules explicitly, so this runs the packaged backend code rather than a source-checkout substitute:

```sh
'/absolute/path/to/MyAgent.app/Contents/Resources/backend/myagent-backend' \
  --batch06-acceptance \
  --operation activate-rollback \
  --app-bundle '/absolute/path/to/MyAgent.app' \
  --app-state-root '/absolute/path/to/application-state' \
  --app-version '<exact bundled app version>' \
  --runtime-id 'llama.cpp-cli' \
  --version '<different installed signed candidate version>'
```

This operation first verifies signed release inputs, then uses the actual release-owned candidate and signed probe-policy path to activate the exact already-installed candidate. The activation transaction executes health and capability probes for the complete dependency closure. It requires a distinct current Last-Known-Good runtime and valid rollback snapshot before mutation, then rolls back and verifies restoration of the exact prior active identity. It never downloads or installs packages and never changes ADR-066 Native Inference routing. It refuses to run when there is no prior rollback target.

After closing and relaunching the packaged app (or after a controlled process-interruption test), run a separate fresh process for recovery verification:

```sh
'/absolute/path/to/MyAgent.app/Contents/Resources/backend/myagent-backend' \
  --batch06-acceptance \
  --operation recover \
  --app-bundle '/absolute/path/to/MyAgent.app' \
  --app-state-root '/absolute/path/to/application-state' \
  --app-version '<exact bundled app version>' \
  --runtime-id 'llama.cpp-cli'
```

The second command invokes the same durable recovery manager used by Backend startup, from the packaged backend executable. A fresh process is required for process-restart evidence; this command does not itself simulate power loss or forcibly terminate the packaged app. Record package build, OS version, commands, outputs, active identities and process lifecycle in the Validation Log. These commands require real release inputs and installed signed binaries; mocked unit tests are not packaged acceptance.

The harness does not prove Windows-native behavior, Darwin hard memory isolation, filesystem power-loss durability, notarization/Team ID policy, or real model inference. ADR-066 bundled-engine readiness remains independent. Batch 06 remains OPEN until each target-specific gate has actual evidence.
## Explicit initial replay-checkpoint provisioning

The packaged acceptance entrypoint also provides a one-time, explicit provisioning operation. Run it only after the release/security review has approved the actual public trust configuration embedded in the signed app bundle:

```sh
'/absolute/path/to/MyAgent.app/Contents/Resources/backend/myagent-backend' \
  --batch06-acceptance \
  --operation provision-replay \
  --confirm-provision-replay \
  --app-bundle '/absolute/path/to/MyAgent.app' \
  --app-state-root '/absolute/path/to/application-state'
```

This verifies the app-bundle code-signature integrity and parses the exact bundled trust config, then explicitly creates the private `runtime-security/runtime-manifest-replay.json` checkpoint at sequence zero for that config's trust domain. It does not fetch a manifest, accept a sequence, create a signing key, modify trust roots, or overwrite an existing checkpoint. A repeated invocation fails closed. The operation requires an existing app-state root and a non-empty valid release trust config; the checked-in `{}` resource is intentionally rejected. Code-signature integrity alone does not prove Team ID or notarization approval, which remain release-owner responsibilities.

After this one-time operation, use the read-only preflight and the activation/rollback/recovery operations above. Record the exact signed app build, trust-domain identifier, provisioning output and operator approval in the release evidence. Never include private signing material in the app bundle or command line.
## ADR-066 bundled llama.cpp real-model inference smoke

To exercise the Native Inference engine independently from managed Runtime acquisition, run the packaged backend against an already-present GGUF model:

```sh
'/absolute/path/to/MyAgent.app/Contents/Resources/backend/myagent-backend' \
  --batch06-acceptance \
  --operation inference-smoke \
  --app-bundle '/absolute/path/to/MyAgent.app' \
  --model-path '/absolute/path/to/an-existing-compatible-model.gguf' \
  --prompt 'Reply with the single word READY.' \
  --max-tokens 16
```

This operation verifies the signed app bundle, then uses `BundledRuntimeVerifier` to require the exact bundled `llama-cli`, accepted bundle inventory/candidate metadata, executable SHA-256/size, nested and outer code signatures, and arm64 architecture. It then invokes the existing `GGUFInferenceService` with the supplied local model and requires a non-empty real response. The report contains response length and SHA-256, not the response text. It does not download a model, use a managed Runtime, modify inference routing, or prove Whisper, ONNX Runtime, MLC-LLM, Vision/mmproj, or all-engine readiness. A compatible local GGUF model and actual packaged engine artifacts are required; if the bundle inventory is absent or not accepted, the operation fails closed.## Batch 2 — signed multi-runtime catalog status

The existing Runtime Manifest v2 is the signed catalog format; it supports multiple packages in one exact-byte Ed25519-signed payload. The separate runtime_source_catalog.json remains discovery-only. A package is eligible for signed release only after its exact host tuple, artifact bytes, entrypoint, dependency closure, capabilities, license, immutable source revision and provenance are reviewed. Signed probe policy is mandatory for production install review; model-specific offers also require the signed model-compatibility profile.

The v2 target parser now accepts Linux CPU and Linux CUDA targets. CUDA is permitted only on Linux/Windows; Metal remains Darwin-only. This expands schema expressiveness and does not approve any artifact.

Production signing is intentionally not performed in this repository session: the production private key, approved artifact host, actual measured archives, endpoint, bundled public trust configuration and production replay checkpoint are external release inputs and are not present. Never substitute a generated test key or guessed asset metadata. Until those inputs pass release review, keep bundled acquisition configuration empty and acquisition fail-closed.
