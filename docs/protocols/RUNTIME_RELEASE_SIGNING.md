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

The product path selected for the current MYAGENT setup is **local-only runtime execution**. The signing, manifest, and remote artifact tools documented above remain release-engineering utilities; they are not an instruction to enable network acquisition in the desktop app. See [Local Runtime Setup](LOCAL_RUNTIME_SETUP.md) for the offline source/build/validation contract. No runtime artifact or trust root is implied by this decision.
