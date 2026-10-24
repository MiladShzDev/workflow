# Runtime Manifest v2 trusted catalog review wiring — 2026-10-24

**Status: source change committed; local validation NOT RUN.**

## Implemented on main

- Added `backend/agent/inference/runtime_manifest_v2_loader.py`: v2 manifests pass through detached Ed25519 signature verification, freshness/replay checks and the typed v2 contract parser before being exposed.
- Updated `backend/agent/inference/runtime_manifest_signatures.py` to accept schema versions 1 and 2 while continuing to reject unsupported versions.
- Updated `backend/agent/inference/runtime_manifest_contract.py` to permit signed sequence/timestamp metadata at the document root while retaining strict validation of package fields.
- Updated `backend/api/native_inference.py`: the explicit catalog-check route now selects the trusted v2 loader for schema-v2 payloads and returns platform-matched candidates with a deterministic fingerprint.
- Added `backend/tests/test_runtime_manifest_v2_loader.py`; adjusted the signature verifier test so schema version 3 remains the unsupported-schema case.
- Updated `docs/roadmap/NATIVE_INFERENCE_DELIVERY_PLAN.md`.

## Safety boundary

V2 candidates are explicitly marked `installable=false` with reason `runtime_v2_installer_not_wired`. This change does not download, stage, install, activate, load or execute a runtime/model. It does not enable generation. The release config must remain fail-closed; no endpoint, host allowlist, public key, trust domain or replay checkpoint was invented or provisioned. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.

## Required local validation

The GitHub connector can edit repository files but does not provide a local checkout/test runner. No local pass is claimed. Run from `backend/`:

```bash
python -m unittest tests.test_runtime_manifest_v2_loader tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_native_inference_api
python -m compileall agent tests
git diff --check
python -m unittest discover -s tests
```

Also inspect the API's v2 response on a controlled fixture with an initialized replay checkpoint; test expiry, invalid signature, replay, wrong target, malformed contract and network failure. Real packaged Desktop validation remains a separate gate.
